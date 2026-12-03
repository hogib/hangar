#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""bench/prov-evidence: what the references in a recording give that its times
do not. README.md beside this file is the protocol; read it before a number.

    run.py --out DIR [--conditions quiet,load,delay,stall-depth_hold,stall-nav]
           [--reps 5] [--seconds 90] [--seed 1] [--root /dev/shm/hg-prov]
    run.py --analyse SESSION [--events events.json]      one session, to stdout
    run.py --report DIR                                  report.md from DIR/runs/*.json again

A run: tools/sim/e2e-depth-ff2.sh's stack (profiles/sim-depth-ff2: the simulator,
nav, depth_hold, the mux, safety, the thrusters, the pairer, the recorder and the
policy module, which has no model here and publishes its neutral output) under
one manager; armed, assisted, depth targets stepped every five seconds; one
condition's disturbance; disarmed; the recorder's session analysed with
provjoin.py and removed. Nothing is trained.

Needs a built tree (make -j8 all) and a python with numpy and torch (the
launcher asks the policy's architecture of the example's model):
~/.cache/hangar-e2e-venv/bin/python, as tools/sim/e2e-depth-ff2.sh does.
"""
import argparse
import glob
import json
import os
import random
import shutil
import signal
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "python"))
sys.path.insert(0, os.path.join(REPO, "tools", "sim"))

import numpy  # noqa: E402

import provjoin  # noqa: E402
from hangar import record  # noqa: E402

LAUNCH = os.path.join(REPO, "tools", "sim", "e2e-depth-ff2.sh")
HANGAR = os.path.join(REPO, "builddir", "hangar")
TARGETS = [3.0, 3.5, 3.0, 2.6, 3.2, 4.0, 3.4, 2.8]
# The modules a `delay` run stops for a moment, in turn by the seed.
DELAYED = ["sim_vehicle", "nav", "depth_hold", "mux", "thrusters", "policy_depth_ff"]
STALLS_MS = [20, 40, 80, 150, 300]


# ---- The session ----------------------------------------------------------------

class Session(object):
    """Every topic file of a recorder's session as one numpy array."""

    def __init__(self, path):
        self.path = path
        self.head, self.a = {}, {}
        for p in sorted(glob.glob(os.path.join(path, "*.hgr"))):
            r = record.open_recording(p)
            if "+" in os.path.basename(p) or r.header.meta:
                continue
            self.head[r.header.name] = r.header
            self.a[r.header.name] = r.array() if r.count else None
        self.name_of = {h.topic_id: n for n, h in self.head.items()}

    def pairs(self):
        """(output topic, input topic) for every topic some message of which
        references a recorded topic."""
        out = []
        for n in sorted(self.a):
            a = self.a[n]
            if a is None or n.startswith("dataset."):
                continue
            ids = set()
            for k in range(a["inputs"].shape[1]):
                ids |= set(numpy.unique(a["inputs"]["topic_id"][a["n_inputs"] > k, k]).tolist())
            for i in sorted(ids):
                m = self.name_of.get(i)
                if m is not None and self.a[m] is not None:
                    out.append((n, m))
        return out


def rows_check(s):
    """The learning loop's own rows. The pairer joins every part of
    dataset.depth_ff by time (asof:0 on the stamps, at the anchor nav.state);
    the policy module names, in each output, the message of each input part it
    read at that tick. Train against serve: how many ticks used another
    ctl.depth_hold.target message than the row of the same anchor holds."""
    pw, ds = s.a.get("policy.depth_ff.wrench"), s.a.get("dataset.depth_ff")
    ns, tg = s.a.get("nav.state"), s.a.get("ctl.depth_hold.target")
    if pw is None or ds is None or ns is None or tg is None:
        return {"error": "policy.depth_ff.wrench, dataset.depth_ff, nav.state or ctl.depth_hold.target not recorded"}
    p_n, _ = provjoin.by_reference(pw, ns, s.head["nav.state"].topic_id)
    p_t, _ = provjoin.by_reference(pw, tg, s.head["ctl.depth_hold.target"].topic_id)
    k = (p_n >= 0) & (p_t >= 0)
    anchor = ns["seq"][p_n[k]]
    used = tg["seq"][p_t[k]].astype(numpy.int64)
    i = numpy.minimum(numpy.searchsorted(ds["anchor_seq"], anchor), len(ds) - 1)
    both = ds["anchor_seq"][i] == anchor
    joined = ds["ctl.depth_hold.target._seq"][i].astype(numpy.int64)
    missing = (ds["missing"][i] != 0)
    d = (used - joined)[both & ~missing]
    res = {"ticks_with_a_row": int(both.sum()), "ticks_without_a_row": int((~both).sum()),
           "rows_with_a_part_missing": int((both & missing).sum()),
           "same_message": int((d == 0).sum()), "another_message": int((d != 0).sum()),
           "policy_read_newer": int((d > 0).sum()), "policy_read_older": int((d < 0).sum())}
    if (d != 0).any():
        sel = numpy.nonzero(both & ~missing)[0][d != 0]
        da = numpy.abs(tg["accel_z"][p_t[k][sel]].astype(numpy.float64) -
                       ds["ctl.depth_hold.target.accel_z"][i[sel]].astype(numpy.float64))
        res["accel_z_difference_max"] = float(da.max())
        res["accel_z_difference_median"] = float(numpy.median(da))
    return res


def built_twice(session, root):
    """hangar's own tool on one module's pairs: `hangar dataset pairs` writes
    the spec of depth_hold's outputs with their Inputs by provenance; the same
    spec with `Join=asof:0` is the join by stamp. Both built from the session
    by `hangar dataset build`, and the joined nav.state message compared row
    by row. It checks provjoin.py against lib/hg's joins, on real data."""
    env = dict(os.environ, HANGAR_ROOT=root)
    p = subprocess.run([HANGAR, "dataset", "pairs", session, "depth_hold"], stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, env=env, timeout=60)
    if p.returncode != 0:
        return {"error": "hangar dataset pairs: " + p.stderr.decode("utf-8", "replace").strip()[:200]}
    text = p.stdout.decode()
    blocks = [b for b in text.split("# depth_hold_") if "Anchor=ctl.depth_hold\n" in b]
    if not blocks:
        return {"error": "no spec for ctl.depth_hold in what hangar dataset pairs printed"}
    spec = "# depth_hold_" + blocks[0]
    ddir = os.path.join(root, "etc", "hangar", "datasets")
    out = {}
    try:
        for name, body in (("prov_ref", spec), ("prov_time", spec.replace("Join=provenance", "Join=asof:0"))):
            with open(os.path.join(ddir, name + ".dataset"), "w") as f:
                f.write(body)
            dst = os.path.join(root, name + ".hgr")
            # It writes <name>.hgr into its working directory.
            b = subprocess.run([HANGAR, "dataset", "build", name, session], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, env=env, timeout=120, cwd=root)
            if b.returncode != 0:
                return {"error": "hangar dataset build %s: %s" % (name, b.stdout.decode("utf-8", "replace").strip()[:200])}
            out[name] = record.open_recording(dst).array()
    finally:
        for name in ("prov_ref", "prov_time"):
            for f in (os.path.join(ddir, name + ".dataset"), os.path.join(root, name + ".hgr")):
                if os.path.exists(f) and name not in out:
                    os.remove(f)
    a, b = out["prov_ref"], out["prov_time"]
    n = min(len(a), len(b))
    same_anchor = bool((a["anchor_seq"][:n] == b["anchor_seq"][:n]).all()) and len(a) == len(b)
    ok = (a["missing"][:n] == 0) & (b["missing"][:n] == 0)
    d = a["nav.state._seq"][:n].astype(numpy.int64) - b["nav.state._seq"][:n].astype(numpy.int64)
    for name in ("prov_ref", "prov_time"):
        os.remove(os.path.join(ddir, name + ".dataset"))
        os.remove(os.path.join(root, name + ".hgr"))
    return {"rows": int(len(a)), "rows_by_time": int(len(b)), "same_anchors": same_anchor,
            "missing_by_reference": int((a["missing"][:n] != 0).sum()),
            "missing_by_time": int((b["missing"][:n] != 0).sum()),
            "rows_compared": int(ok.sum()), "another_nav_state_message": int((d[ok] != 0).sum())}


def analyse(path, events=None, root=None):
    s = Session(path)
    res = {"pairs": {}, "stale": {}, "transitive": {}, "topics": {}}
    for n, h in s.head.items():
        a = s.a[n]
        if a is None or h.rate_mhz == 0:
            continue
        res["topics"][n] = {"messages": int(len(a)), "rate_hz": h.rate_mhz / 1000.0,
                            "stale_after_ms": h.stale_after_ns / 1e6,
                            "slot_flag_stale": int((a["flags"] & provjoin.SLOT_STALE != 0).sum()),
                            "recorder_gaps": int((a["gap"] != 0).sum()),
                            "publish_minus_stamp_median_us": float(numpy.median(
                                provjoin.times(a, "publish") - provjoin.times(a, "stamp")) / 1e3)}
    for o, i in s.pairs():
        hi = s.head[i]
        key = "%s <- %s" % (o, i)
        res["pairs"][key] = provjoin.pair_report(s.a[o], s.a[i], hi.topic_id, hi.rate_mhz)
        if hi.stale_after_ns:
            res["stale"][key] = provjoin.stale_report(s.a[o], s.a[i], hi.topic_id, hi.stale_after_ns)
        res["transitive"][key] = provjoin.transitive_report(s.a[o], s.a[i], hi.topic_id)
    res["rows"] = rows_check(s)
    if root:
        res["built_twice"] = built_twice(path, root)
    if events:
        res["injected"] = stalls_by_duration(s, events)
    return res


def rests_on(s, topic, root, seen=()):
    """For each message of `topic`: the index of the message of `root` it rests
    on through the recorded references, over any chain of recorded topics (the
    oldest, where several chains reach it); -1 where none does."""
    a = s.a[topic]
    best = numpy.full(len(a), -1, numpy.int64)
    for o, i in s.pairs():
        if o != topic or i in seen or s.a[i] is None:
            continue
        idx, _ = provjoin.by_reference(a, s.a[i], s.head[i].topic_id)
        if i == root:
            via = numpy.where(idx >= 0, idx, -1)
        else:
            sub = rests_on(s, i, root, seen + (topic,))
            via = numpy.where(idx >= 0, sub[numpy.maximum(idx, 0)], -1)
        best = numpy.where((via >= 0) & ((best < 0) | (via < best)), via, best)
    return best


def stalls_by_duration(s, events):
    """Per stall the injector made, by its length and by topic downstream of
    the stopped module. The stopped module's topic (`root`) is stale at a
    moment if its newest message published by then is older than its
    StaleAfter; 2 ms each side of that bound are left out. Of the downstream
    messages published from the stop to 40 ms after its end:

    fresh: published while the root was not stale; `fresh_flagged` of them
        carry slot flag bit 0 (a false alarm), `fresh_reused` a reference
        marked reused.
    stale: published while it was. Each is `flagged` (slot flag bit 0), or
        `rests_unflagged`: unflagged, and its references lead to a message of
        the root (`rests_age_max_ms`: that message's age at the publish), or
        `apart`: unflagged, and no reference leads to the root: the module had
        stopped using it."""
    out = {}
    cache = {}
    for e in events:
        if e.get("name") != "stall":
            continue
        root = e.get("root")
        if root is None or s.a.get(root) is None:
            continue
        ms = e["asked_ms"]
        by = out.setdefault(str(ms), {"stalls": 0, "held_ms_max": 0.0, "topics": {}})
        by["stalls"] += 1
        by["held_ms_max"] = max(by["held_ms_max"], e["held_ms"])
        bound = s.head[root].stale_after_ns
        pr = provjoin.times(s.a[root], "publish")
        for o in e.get("watch", []):
            a = s.a.get(o)
            if a is None:
                continue
            r = by["topics"].setdefault(o, {"fresh": 0, "fresh_flagged": 0, "fresh_reused": 0, "stale": 0,
                                            "flagged": 0, "rests_unflagged": 0, "apart": 0, "rests_age_max_ms": 0.0})
            if o not in cache:
                cache[o] = rests_on(s, o, root)
            rest = cache[o]
            p = provjoin.times(a, "publish")
            k = (p >= e["t0"]) & (p <= e["t1"] + 40_000_000)
            j = provjoin.asof(pr, p)
            age = numpy.where(j >= 0, p - pr[numpy.maximum(j, 0)], 0)
            flag = (a["flags"] & provjoin.SLOT_STALE) != 0
            stale = k & (age > bound + 2_000_000)
            fresh = k & (age < bound - 2_000_000)
            reused = ((a["inputs"]["flags"] & provjoin.REF_REUSED) != 0)
            reused = (reused & (numpy.arange(reused.shape[1])[None, :] < a["n_inputs"][:, None])).any(1)
            r["fresh"] += int(fresh.sum())
            r["fresh_flagged"] += int((fresh & flag).sum())
            r["fresh_reused"] += int((fresh & reused).sum())
            r["stale"] += int(stale.sum())
            r["flagged"] += int((stale & flag).sum())
            silent = stale & ~flag & (rest >= 0)
            r["rests_unflagged"] += int(silent.sum())
            r["apart"] += int((stale & ~flag & (rest < 0)).sum())
            if silent.any():
                r["rests_age_max_ms"] = max(r["rests_age_max_ms"],
                                            float((p[silent] - pr[rest[silent]]).max() / 1e6))
    return out


# ---- A run ----------------------------------------------------------------------

def sh(args, env, check=True, timeout=120):
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=timeout)
    out = p.stdout.decode("utf-8", "replace")
    if check and p.returncode != 0:
        raise RuntimeError("%s: %s" % (" ".join(args), out[-600:]))
    return out


def pids(env):
    out = {}
    for line in sh([HANGAR, "status"], env).splitlines():
        f = line.split()
        if len(f) >= 3 and f[1] == "ready" and f[2].isdigit():
            out[f[0]] = int(f[2])
    return out


class Injector(threading.Thread):
    """A condition's disturbance, from its own seeded generator. Every stop is
    undone in a finally: a module is never left stopped."""

    def __init__(self, cond, seed, seconds, pid, events):
        threading.Thread.__init__(self, daemon=True)
        self.cond, self.rng, self.seconds, self.pid, self.events = cond, random.Random(seed), seconds, pid, events
        self.stop = False
        self.spinners = []

    def hold(self, name, ms):
        pid = self.pid[name]
        t0 = time.monotonic_ns()
        os.kill(pid, signal.SIGSTOP)
        try:
            time.sleep(ms / 1e3)
        finally:
            os.kill(pid, signal.SIGCONT)
        t1 = time.monotonic_ns()
        return t0, t1

    def run(self):
        end = time.monotonic() + self.seconds
        if self.cond == "load":
            n = (os.cpu_count() or 4) + 2
            for _ in range(n):
                # They end by themselves, whatever happens to this script.
                self.spinners.append(subprocess.Popen(
                    ["timeout", str(int(self.seconds) + 5), "sh", "-c", "while :; do :; done"]))
            self.events.append({"name": "load", "spinners": n, "t": time.monotonic_ns()})
            while time.monotonic() < end and not self.stop:
                time.sleep(0.2)
            for p in self.spinners:
                p.terminate()
            for p in self.spinners:
                p.wait()
        elif self.cond == "delay":
            while time.monotonic() < end and not self.stop:
                time.sleep(self.rng.uniform(0.1, 0.4))
                name, ms = self.rng.choice(DELAYED), self.rng.uniform(2, 30)
                t0, t1 = self.hold(name, ms)
                self.events.append({"name": "delay", "module": name, "asked_ms": round(ms, 2),
                                    "held_ms": round((t1 - t0) / 1e6, 2), "t0": t0, "t1": t1})
        elif self.cond.startswith("stall-"):
            name = self.cond[6:]
            # The topics downstream of the stopped module. policy.depth_ff.wrench is not
            # among them: with no model it sets the slot flag on every message.
            watch = {"depth_hold": ["ctl.wrench", "thr.cmd"],
                     "nav": ["ctl.depth_hold", "ctl.wrench", "thr.cmd"]}.get(name, [])
            while time.monotonic() < end - 2.5 and not self.stop:
                order = STALLS_MS[:]
                self.rng.shuffle(order)
                for ms in order:
                    time.sleep(2.0)
                    if time.monotonic() >= end - 0.5 or self.stop:
                        break
                    t0, t1 = self.hold(name, ms)
                    self.events.append({"name": "stall", "module": name, "asked_ms": ms,
                                        "held_ms": round((t1 - t0) / 1e6, 2), "t0": t0, "t1": t1, "watch": watch,
                                        "root": {"depth_hold": "ctl.depth_hold", "nav": "nav.state"}.get(name)})
        else:
            while time.monotonic() < end and not self.stop:
                time.sleep(0.2)


def one_run(cond, rep, seed, seconds, root, keep=None):
    os.environ["HANGAR_BIN"] = HANGAR
    os.environ["PATH"] = os.path.dirname(HANGAR) + os.pathsep + os.environ.get("PATH", "")
    import e2e_depth_ff as E  # the operator's calls (tools/sim)
    env = dict(os.environ, E2E_ROOT=root, E2E_SEED=str(seed), HANGAR_ROOT=root,
               E2E_PYTHON=sys.executable)
    os.environ["HANGAR_ROOT"] = root
    E.HANGAR = HANGAR
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root)
    events = [{"name": "start", "condition": cond, "rep": rep, "seed": seed, "seconds": seconds,
               "t": time.monotonic_ns(), "load_average": os.getloadavg()[0]}]
    sh(["bash", LAUNCH, "up"], env)
    try:
        E.T0 = E.now()
        log = E.Log(os.path.join(root, "events.log"))
        E.arm(log)
        E.set_mode(log, "assisted")
        time.sleep(3.0)                      # the descent's first seconds, undisturbed
        inj = Injector(cond, seed, seconds, pids(env), events)
        inj.start()
        end, k = time.monotonic() + seconds, 0
        try:
            while time.monotonic() < end:
                E.call("depth_hold.set", depth_m=TARGETS[k % len(TARGETS)])
                k += 1
                time.sleep(min(5.0, max(0.1, end - time.monotonic())))
        finally:
            inj.stop = True
            inj.join(timeout=20)
        events.append({"name": "end", "t": time.monotonic_ns(), "load_average": os.getloadavg()[0],
                       "status": sh([HANGAR, "status"], env, check=False)})
        try:
            E.call("safety.disarm")
        except Exception as e:  # noqa: BLE001
            events.append({"name": "disarm failed", "error": str(e)})
        time.sleep(0.5)
    finally:
        sh(["bash", LAUNCH, "down"], env, check=False)
    sessions = sorted(glob.glob(os.path.join(root, "var", "lib", "hangar", "recorder", "sessions", "*", "")))
    if not sessions:
        raise RuntimeError("no session under %s" % root)
    res = analyse(sessions[-1], events, root)
    res["sessions"] = len(sessions)
    res["events"] = [e for e in events if e["name"] in ("start", "end", "load", "disarm failed")]
    res["disturbances"] = sum(1 for e in events if e["name"] in ("delay", "stall"))
    fails = [ln for ln in res["events"][1].get("status", "").splitlines()[2:] if ln.split()[3:4] not in (["0"], [])]
    res["modules_that_failed"] = fails
    if keep:
        shutil.copytree(sessions[-1], keep)
    shutil.rmtree(root, ignore_errors=True)
    return res


# ---- The report -----------------------------------------------------------------

def load_runs(out):
    runs = {}
    for p in sorted(glob.glob(os.path.join(out, "runs", "*.json"))):
        r = json.load(open(p))
        runs.setdefault(r["condition"], []).append(r)
    return runs


def total(runs, path):
    v = 0
    for r in runs:
        x = r
        for k in path:
            x = x.get(k, {}) if isinstance(x, dict) else {}
        v += x if isinstance(x, (int, float)) else 0
    return v


def worst_value(runs, key, method):
    """The largest and the median-of-medians difference of the input's first
    float field over the rows that differ, with the field's name and step."""
    best = None
    for r in runs:
        vals = r["pairs"].get(key, {}).get("by_time", {}).get(method, {}).get("values")
        if not vals:
            continue
        f = sorted(vals)[0] if "depth_m" not in vals else "depth_m"
        for cand in ("heave", "accel_z", "depth_m"):
            if cand in vals:
                f = cand
                break
        v = vals[f]
        if best is None or v["max"] > best[1]:
            best = (f, v["max"], v["median"], v["step"])
    return best


def markdown(out):
    runs = load_runs(out)
    conds = [c for c in ("quiet", "load", "delay", "stall-depth_hold", "stall-nav") if c in runs] + \
            [c for c in sorted(runs) if c not in ("quiet", "load", "delay", "stall-depth_hold", "stall-nav")]
    L = ["# bench/prov-evidence: results", "",
         "Written by `run.py --report`; the protocol and what the numbers mean are in "
         "[../README.md](../README.md). **A laptop and a simulator: not a result about the vehicle.**", ""]
    L += ["## Runs", "", "| condition | runs | seeds | seconds each | disturbances | load average at start | modules that failed |",
          "|---|---|---|---|---|---|---|"]
    for c in conds:
        rs = runs[c]
        L.append("| %s | %d | %s | %s | %d | %s | %d |" % (
            c, len(rs), ", ".join(str(r["seed"]) for r in rs), rs[0]["seconds"],
            sum(r.get("disturbances", 0) for r in rs),
            ", ".join("%.1f" % r["events"][0]["load_average"] for r in rs),
            sum(len(r.get("modules_that_failed", [])) for r in rs)))
    L += ["", "## 1. The message a module read, by reference and by time", "",
          "Outputs summed over a condition's runs. `differ` = the join by time names another input message "
          "than the reference (or none). In brackets: of those, joined a newer message / an older one / none.", ""]
    keys = []
    for c in conds:
        for r in runs[c]:
            for k in r["pairs"]:
                if k not in keys and not k.endswith(".req") and ".rep <-" not in k and "safety.state <-" not in k:
                    keys.append(k)
    for c in conds:
        L += ["### %s" % c, "", "| output <- input | outputs with a reference | reused | as-of stamp | nearest stamp | as-of publish | nearest publish |",
              "|---|---|---|---|---|---|---|"]
        for k in keys:
            n = total(runs[c], ("pairs", k, "with_reference")) - total(runs[c], ("pairs", k, "reference_not_recorded"))
            if not n:
                continue
            cells = []
            for m in provjoin.METHODS:
                d = total(runs[c], ("pairs", k, "by_time", m, "differ"))
                cells.append("%d (%.3f %%) [%d/%d/%d]" % (
                    d, 100.0 * d / n, total(runs[c], ("pairs", k, "by_time", m, "newer")),
                    total(runs[c], ("pairs", k, "by_time", m, "older")), total(runs[c], ("pairs", k, "by_time", m, "none"))))
            L.append("| `%s` | %d | %d | %s |" % (k, n, total(runs[c], ("pairs", k, "reused")), " | ".join(cells)))
        L.append("")
    L += ["### Run by run: the as-of join by stamp", "",
          "The share of a pair's outputs for which the as-of join by stamp names another message, in each run "
          "(in the order of the seeds). It is set by where the two modules' 50 Hz ticks fell against each other "
          "when they started, which no run controls.", "", "| condition | output <- input | each run (%) |", "|---|---|---|"]
    for c in conds:
        for k in keys:
            per = []
            for r in runs[c]:
                v = r["pairs"].get(k, {})
                n = v.get("with_reference", 0) - v.get("reference_not_recorded", 0)
                if n:
                    per.append("%.2f" % (100.0 * v["by_time"]["asof_stamp"]["differ"] / n))
            if per and any(float(x) for x in per):
                L.append("| %s | `%s` | %s |" % (c, k, ", ".join(per)))
    L.append("")
    L += ["### How far off the values are, where the as-of join by stamp differs", "",
          "The largest difference over a condition's runs of one field of the input between the message joined "
          "and the message read; `step` is the field's median change from one message to the next.", "",
          "| condition | output <- input | field | largest | median (of that run) | step |", "|---|---|---|---|---|---|"]
    for c in conds:
        for k in keys:
            w = worst_value(runs[c], k, "asof_stamp")
            if w:
                L.append("| %s | `%s` | `%s` | %.4g | %.4g | %.4g |" % (c, k, w[0], w[1], w[2], w[3]))
    L += ["", "### The learning loop's rows against what the policy read", "",
          "`dataset.depth_ff` is joined by time by design (as-of the anchor's stamp); the policy's output names the "
          "`ctl.depth_hold.target` message it read at the same anchor.", "",
          "| condition | ticks with a row | same message | another | policy read newer | older | rows with a part missing | largest accel_z difference |",
          "|---|---|---|---|---|---|---|---|"]
    for c in conds:
        rs = runs[c]
        mx = max([r["rows"].get("accel_z_difference_max", 0.0) for r in rs] or [0.0])
        L.append("| %s | %d | %d | %d | %d | %d | %d | %.4g |" % (
            c, total(rs, ("rows", "ticks_with_a_row")), total(rs, ("rows", "same_message")),
            total(rs, ("rows", "another_message")), total(rs, ("rows", "policy_read_newer")),
            total(rs, ("rows", "policy_read_older")), total(rs, ("rows", "rows_with_a_part_missing")), mx))
    L += ["", "### The same pairs built twice by `hangar dataset build`", "",
          "`ctl.depth_hold` with its `nav.state` by `Join=provenance` and by `Join=asof:0`: lib/hg's own joins, "
          "which must agree with the first table's `ctl.depth_hold <- nav.state`, as-of stamp.", "",
          "| condition | rows | compared | another nav.state message | provjoin.py's count | missing by reference / by time |", "|---|---|---|---|---|---|"]
    for c in conds:
        rs = [r for r in runs[c] if "error" not in r.get("built_twice", {"error": 1})]
        errs = len(runs[c]) - len(rs)
        L.append("| %s | %d | %d | %d | %d | %d / %d |%s" % (
            c, total(rs, ("built_twice", "rows")), total(rs, ("built_twice", "rows_compared")),
            total(rs, ("built_twice", "another_nav_state_message")),
            total(rs, ("pairs", "ctl.depth_hold <- nav.state", "by_time", "asof_stamp", "differ")),
            total(rs, ("built_twice", "missing_by_reference")), total(rs, ("built_twice", "missing_by_time")),
            " (%d runs: build refused)" % errs if errs else ""))
    L += ["", "## 2. Stale inputs", "",
          "Truth from the recorded publish times: the input topic's newest message was older than its `StaleAfter` "
          "when the output was published (2 ms each side of the bound counted apart). Flagged = the output's "
          "reference to that input carries `stale` or `absent`. `stamp would flag` = the output's own "
          "`publish - stamp` exceeds the same bound: what a reader with the message's times alone has.", ""]
    for c in conds:
        rows = []
        for k in keys:
            s = total(runs[c], ("stale", k, "stale"))
            ff = total(runs[c], ("stale", k, "fresh_flagged"))
            if not s and not ff:
                continue
            mx = max([r["stale"].get(k, {}).get("stale_publish_minus_stamp_max_ms") or 0.0 for r in runs[c]])
            rows.append("| `%s` | %d | %d | %d | %d | %d | %d | %d (%d flagged) | %d | %.3f |" % (
                k, total(runs[c], ("stale", k, "outputs_with_reference")), s,
                total(runs[c], ("stale", k, "stale_flagged")), total(runs[c], ("stale", k, "stale_unflagged")),
                total(runs[c], ("stale", k, "stale_slot_flag")), ff,
                total(runs[c], ("stale", k, "at_the_bound")), total(runs[c], ("stale", k, "at_the_bound_flagged")),
                total(runs[c], ("stale", k, "stamp_would_flag")), mx))
        if rows:
            L += ["### %s" % c, "",
                  "| output <- input | outputs | from a stale input | flagged | **unflagged** | slot flag set | fresh but flagged | at the bound | stamp would flag | largest publish - stamp (ms) |",
                  "|---|---|---|---|---|---|---|---|---|---|"] + rows + [""]
    L += ["### Does the flag travel", "",
          "Messages that reference a message carrying slot flag bit 0 (computed from stale inputs), and whether "
          "they carry it too.", "",
          "| condition | output <- input | reference a flagged message | carry the flag | **do not** |", "|---|---|---|---|---|"]
    for c in conds:
        for k in keys:
            n = total(runs[c], ("transitive", k, "reference_flagged_message"))
            if n and not k.startswith("policy."):
                L.append("| %s | `%s` | %d | %d | %d |" % (c, k, n, total(runs[c], ("transitive", k, "and_carry_the_flag")),
                                                           total(runs[c], ("transitive", k, "and_do_not"))))
    L += ["", "### By the length of the stall", "",
          "Messages of the topics downstream of the stopped module, from the stop to 40 ms after its end. "
          "`fresh`: published while the stopped module's own topic was not yet stale (its newest message younger "
          "than the bound, less 2 ms); `stale`: while it was (older than the bound plus 2 ms). A message "
          "published in the stale part is `flagged` (slot flag bit 0), or `apart` (unflagged, and no chain of "
          "references leads from it to the stopped module's topic: the module had stopped using it), or `rests on "
          "it, unflagged` (a chain of references leads to a message of that topic), with the largest age of "
          "that message at the publish.", "",
          "| condition | asked (ms) | stalls | topic | fresh | of those flagged | of those `reused` | stale | flagged | apart | **rests on it, unflagged** | its age, largest (ms) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in conds:
        ms = sorted({m for r in runs[c] for m in r.get("injected", {})}, key=float)
        for m in ms:
            topics = []
            for r in runs[c]:
                for t in r.get("injected", {}).get(m, {}).get("topics", {}):
                    if t not in topics:
                        topics.append(t)
            for t in topics:
                g = lambda f: total(runs[c], ("injected", m, "topics", t, f))  # noqa: E731
                mx = max(r.get("injected", {}).get(m, {}).get("topics", {}).get(t, {}).get("rests_age_max_ms", 0.0)
                         for r in runs[c])
                L.append("| %s | %s | %d | `%s` | %d | %d | %d | %d | %d | %d | %d | %s |" % (
                    c, m, total(runs[c], ("injected", m, "stalls")), t, g("fresh"), g("fresh_flagged"),
                    g("fresh_reused"), g("stale"), g("flagged"), g("apart"), g("rests_unflagged"),
                    "%.1f" % mx if mx else "-"))
    L.append("")
    return "\n".join(L)


def machine():
    def read(p):
        try:
            return open(p).read().strip()
        except OSError:
            return ""
    cpu = ""
    for line in read("/proc/cpuinfo").splitlines():
        if line.startswith("model name"):
            cpu = line.split(":", 1)[1].strip()
            break
    return {"cpu": cpu, "cpus": os.cpu_count(), "kernel": os.uname().release,
            "governor": read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
            "python": sys.version.split()[0], "numpy": numpy.__version__,
            "commit": subprocess.run(["git", "-C", REPO, "describe", "--always", "--dirty"],
                                     stdout=subprocess.PIPE).stdout.decode().strip()}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out")
    ap.add_argument("--conditions", default="quiet,load,delay,stall-depth_hold,stall-nav")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--seconds", type=float, default=90.0)
    ap.add_argument("--seed", type=int, default=1, help="the first run's; each later run of a condition takes the next")
    ap.add_argument("--root", default="/dev/shm/hg-prov")
    ap.add_argument("--keep-session", help="a directory: the first run's session is copied there")
    ap.add_argument("--analyse", help="a session directory: its analysis as JSON, and nothing run")
    ap.add_argument("--report", help="a results directory: report.md from its runs/*.json, and nothing run")
    a = ap.parse_args()
    if a.analyse:
        json.dump(analyse(a.analyse), sys.stdout, indent=1)
        return 0
    if a.report:
        open(os.path.join(a.report, "report.md"), "w").write(markdown(a.report))
        return 0
    if not a.out:
        ap.error("--out is needed")
    os.makedirs(os.path.join(a.out, "runs"), exist_ok=True)
    json.dump(dict(machine(), conditions=a.conditions, reps=a.reps, seconds=a.seconds, seed=a.seed),
              open(os.path.join(a.out, "machine.json"), "w"), indent=1)
    first = True
    # Interleaved: one run of each condition, then the next of each.
    for rep in range(a.reps):
        for cond in a.conditions.split(","):
            seed = a.seed + rep
            print("== %s, run %d, seed %d" % (cond, rep, seed), flush=True)
            res = one_run(cond, rep, seed, a.seconds, a.root, a.keep_session if first else None)
            first = False
            res.update(condition=cond, rep=rep, seed=seed, seconds=a.seconds)
            json.dump(res, open(os.path.join(a.out, "runs", "%s-%d.json" % (cond, rep)), "w"), indent=1)
    open(os.path.join(a.out, "report.md"), "w").write(markdown(a.out))
    print("results: %s/report.md" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
