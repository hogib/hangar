# SPDX-License-Identifier: GPL-3.0-or-later
"""Which input message belongs to an output: by reference, and by time.

The analysis of bench/prov-evidence (README.md there is the protocol). Pure
functions over numpy arrays, so python/tests/test_prov_evidence.py checks them
on recordings made up by hand, without a manager.

A recording (python/hangar/record.py) gives, for every message of a topic,
its seq, stamp_ns (the writer's: whatever time it chose to give), publish_ns
(the library's clock at the publish) and the references the writer's library
recorded: {topic_id, flags, seq} of each input message. The reference is what
the module read; the joins by time below are what a reader without references
would have to do instead.

    truth = by_reference(out, inp, inp_topic_id)       # index into inp, -1: none
    cand  = asof(times(inp, "stamp"), times(out, "stamp"))
    compare(truth, cand, out, inp)                     # counts, and value differences
"""
import numpy

# Reference flags (lib/hg: docs/01-topics.md, "Slot header").
REF_REUSED = 1
REF_STALE = 2
REF_ABSENT = 4
SLOT_STALE = 1      # slot flag bit 0: computed from stale inputs

METHODS = ("asof_stamp", "nearest_stamp", "asof_publish", "nearest_publish")


def times(a, which):
    """A topic's times as int64. "stamp": stamp_ns, or publish_ns where the
    message was published without a stamp (docs/06-recorder.md, "Joins": the
    rule of hangar's own asof join). "publish": publish_ns, the time a bag's
    record time approximates."""
    pub = a["publish_ns"].astype(numpy.int64)
    if which == "publish":
        return pub
    st = a["stamp_ns"].astype(numpy.int64)
    return numpy.where(st == 0, pub, st)


def by_reference(out, inp, inp_tid):
    """For each record of `out`: the index in `inp` of the message it names as
    its input of topic `inp_tid`, and that reference's flags. Index -1: it
    names none of that topic; -2: it names one that is not in the recording
    (from before it began, or lost by the recorder)."""
    n = len(out)
    idx = numpy.full(n, -1, numpy.int64)
    flags = numpy.zeros(n, numpy.uint32)
    if n == 0:
        return idx, flags
    refs = out["inputs"]
    m = (refs["topic_id"] == inp_tid) & (numpy.arange(refs.shape[1])[None, :] < out["n_inputs"][:, None])
    has = m.any(1)
    k = m.argmax(1)
    rows = numpy.arange(n)
    seq = refs["seq"][rows, k]
    flags = numpy.where(has, refs["flags"][rows, k], 0).astype(numpy.uint32)
    if len(inp) == 0:
        idx[has] = -2
        return idx, flags
    i = numpy.minimum(numpy.searchsorted(inp["seq"], seq), len(inp) - 1)
    found = inp["seq"][i] == seq
    idx = numpy.where(has, numpy.where(found, i, -2), -1).astype(numpy.int64)
    return idx, flags


def asof(t_in, t_out):
    """The newest input at or before each output's time: index, -1 when none.
    `t_in` must not decrease (what docs/01 asks of every writer)."""
    return (numpy.searchsorted(t_in, t_out, side="right") - 1).astype(numpy.int64)


def nearest(t_in, t_out, tol_ns):
    """The input nearest in time to each output, before or after it, if within
    tol_ns: what an approximate-time synchroniser amounts to for two topics.
    Index, -1 when none is within the tolerance. A tie goes to the earlier."""
    n = len(t_in)
    if n == 0:
        return numpy.full(len(t_out), -1, numpy.int64)
    lo = numpy.searchsorted(t_in, t_out, side="right") - 1
    hi = lo + 1
    d_lo = numpy.where(lo >= 0, t_out - t_in[numpy.maximum(lo, 0)], numpy.iinfo(numpy.int64).max)
    d_hi = numpy.where(hi < n, t_in[numpy.minimum(hi, n - 1)] - t_out, numpy.iinfo(numpy.int64).max)
    pick = numpy.where(d_hi < d_lo, hi, lo)
    d = numpy.minimum(d_lo, d_hi)
    return numpy.where(d <= tol_ns, pick, -1).astype(numpy.int64)


def candidates(out, inp, tol_ns):
    """The four joins by time, each an index into `inp` for every `out`."""
    si, so = times(inp, "stamp"), times(out, "stamp")
    pi, po = times(inp, "publish"), times(out, "publish")
    return {"asof_stamp": asof(si, so), "nearest_stamp": nearest(si, so, tol_ns),
            "asof_publish": asof(pi, po), "nearest_publish": nearest(pi, po, tol_ns)}


def float_fields(a):
    """The payload's scalar float fields (the record header's fields left out)."""
    head = ("seq", "stamp_ns", "publish_ns", "n_inputs", "flags", "gap", "inputs")
    return [n for n in a.dtype.names
            if n not in head and a.dtype[n].kind == "f" and a.dtype[n].shape == ()]


def compare(truth, cand, inp):
    """Counts over the outputs that have a reference in the recording
    (truth >= 0). `differ` = the join by time gave another message (or none);
    `none` = it gave none; `newer`/`older` = it gave a later/an earlier message
    than the one read; `off_max` = the largest distance in messages. `values`:
    per float field of the input, how far the joined message's value is from
    the read one's, over the rows that differ, and `step`, the median change
    between consecutive messages of the topic, for scale."""
    k = truth >= 0
    t, c = truth[k], cand[k]
    none = c < 0
    off = numpy.where(none, 0, c - t)
    res = {"n": int(k.sum()), "differ": int((none | (off != 0)).sum()), "none": int(none.sum()),
           "newer": int((off > 0).sum()), "older": int((off < 0).sum()),
           "off_max": int(numpy.abs(off).max()) if len(off) else 0}
    d = ~none & (off != 0)
    if d.any():
        vals = {}
        for f in float_fields(inp):
            x = inp[f].astype(numpy.float64)
            dv = numpy.abs(x[c[d]] - x[t[d]])
            step = numpy.abs(numpy.diff(x))
            vals[f] = {"median": float(numpy.median(dv)), "max": float(dv.max()),
                       "step": float(numpy.median(step)) if len(step) else 0.0}
        res["values"] = vals
    return res


def pair_report(out, inp, inp_tid, inp_rate_mhz):
    """One (output topic, input topic) pair: the reference's counts and each
    join by time against it. The tolerance of the nearest joins is half the
    input's period (a quarter second for a topic without a rate)."""
    tol = int(0.5e12 / inp_rate_mhz) if inp_rate_mhz else 250_000_000
    truth, rflags = by_reference(out, inp, inp_tid)
    rep = {"outputs": int(len(out)), "with_reference": int((truth != -1).sum()),
           "reference_not_recorded": int((truth == -2).sum()),
           "reused": int(((rflags & REF_REUSED) != 0)[truth >= 0].sum()),
           "tolerance_ms": tol / 1e6, "by_time": {}}
    if (truth >= 0).any():
        for name, c in candidates(out, inp, tol).items():
            rep["by_time"][name] = compare(truth, c, inp)
    return rep


def stale_report(out, inp, inp_tid, stale_after_ns, margin_ns=2_000_000):
    """One (output, rated input) pair, for the stale-input experiment.

    Truth, from the recorded publish times alone: at an output's publish the
    input topic was stale if its newest message published at or before that
    moment is older than stale_after_ns. `margin_ns` each side of the bound is
    left out of the counts of misses and false alarms and counted as `at the
    bound`: the library reads the clock for its check some microseconds before
    the publish time it records.

    Flagged = the reference carries `stale` or `absent`. What a reader with
    the output's own times alone sees is `publish - stamp`: `stamp_would_flag`
    counts the truly stale outputs for which that exceeds the same bound."""
    truth, rflags = by_reference(out, inp, inp_tid)
    pi = times(inp, "publish")
    j_all = asof(pi, times(out, "publish")) if len(inp) else numpy.full(len(out), -1, numpy.int64)
    # An output from before the recording's first input message: its input's age is not known.
    k = (truth != -1) & (j_all >= 0)
    po = times(out, "publish")[k]
    j = j_all[k]
    age = po - pi[j] if len(inp) else po
    flagged = (rflags[k] & (REF_STALE | REF_ABSENT)) != 0
    slot = (out["flags"][k] & SLOT_STALE) != 0
    stale = age > stale_after_ns + margin_ns
    fresh = age < stale_after_ns - margin_ns
    edge = ~stale & ~fresh
    lag = (po - times(out, "stamp")[k])
    res = {"outputs_with_reference": int(k.sum()), "bound_ms": stale_after_ns / 1e6,
           "stale": int(stale.sum()), "stale_flagged": int((stale & flagged).sum()),
           "stale_unflagged": int((stale & ~flagged).sum()),
           "stale_slot_flag": int((stale & slot).sum()),
           "fresh": int(fresh.sum()), "fresh_flagged": int((fresh & flagged).sum()),
           "at_the_bound": int(edge.sum()), "at_the_bound_flagged": int((edge & flagged).sum()),
           "stamp_would_flag": int((stale & (lag > stale_after_ns)).sum()),
           "stale_publish_minus_stamp_max_ms": float(lag[stale].max() / 1e6) if stale.any() else None,
           "stale_age_max_ms": float(age[stale].max() / 1e6) if stale.any() else None}
    return res


def transitive_report(down, up, up_tid):
    """Does the flag travel: of the messages of `down` that reference a message
    of `up` carrying slot flag bit 0, how many carry it themselves."""
    truth, _ = by_reference(down, up, up_tid)
    k = truth >= 0
    upflag = (up["flags"][truth[k]] & SLOT_STALE) != 0
    dflag = (down["flags"][k] & SLOT_STALE) != 0
    return {"reference_flagged_message": int(upflag.sum()), "and_carry_the_flag": int((upflag & dflag).sum()),
            "and_do_not": int((upflag & ~dflag).sum()),
            "flagged_without_a_flagged_reference": int((~upflag & dflag).sum())}
