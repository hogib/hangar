# bench/prov-evidence: what the references give that the times do not

Every message hangar publishes records which input messages its module had read
([docs/01](../../docs/01-topics.md#provenance-and-input-validity)), and whether one of
them was stale. This folder asks what that is worth, with two experiments on one
simulated stack:

1. **Which input message did an output come from?** Answered from the references, and
   answered again from times alone, the way a recording without references has to be
   turned into pairs. How often do the two disagree, and by how much in the values?
2. **Does an output computed from a stale input say so?** A module is stopped on
   purpose; the messages downstream are counted: flagged, unflagged, and what a reader
   with the message's times alone could have told.

**Everything here is a laptop and a simulator. None of it is a result about the
vehicle**, and none of it was run on the Pi. The numbers are in
[2026-12-03/report.md](2026-12-03/report.md); the short version, with what went against
the expectation first, is [below](#what-was-found-2026-12-03).

```sh
make -j8 all
make check-prov-evidence            # the analysis on made-up recordings: 12 tests, part of make check
make prov-evidence PROV_OUT=bench/prov-evidence/<date>     # the runs: about 45 minutes
~/.cache/hangar-e2e-venv/bin/python bench/prov-evidence/run.py --report bench/prov-evidence/<date>
```

| File | |
|---|---|
| `provjoin.py` | the joins and the counts: pure functions over numpy arrays |
| `run.py` | the runs, the per-session analysis, `report.md` |
| `../../python/tests/test_prov_evidence.py` | `provjoin.py` on fixed-step models, where what was read is known by construction |
| `<date>/runs/<condition>-<n>.json` | every count of one run; `<date>/machine.json`; `<date>/report.md` |

## Protocol

**The stack.** [profiles/sim-depth-ff2](../../profiles/sim-depth-ff2/README.md) under one
manager, started by `tools/sim/e2e-depth-ff2.sh up`: `sim_vehicle` standalone (200 Hz),
`nav`, `depth_hold`, the mux, `safety`, `thrusters`, the pairer, the recorder (every
topic `full`) and `policy_depth_ff`. **Nothing is trained**: the policy module has no
model, publishes its neutral output at every anchor, and records its references as it
would with one. A run: arm, `assisted`, a depth target stepped every five seconds
between 2.6 and 4 m, three undisturbed seconds, then 90 s of one condition; disarm; the
recorder's session is analysed and removed.

**Conditions**, five runs each, interleaved (one run of each condition, then the next
of each), the simulator's seed and the disturbance's generator both 1 to 5:

| | |
|---|---|
| `quiet` | nothing added |
| `load` | 14 busy loops (the CPU count plus two) at the same priority, ending by themselves (`timeout`) |
| `delay` | one of `sim_vehicle`, `nav`, `depth_hold`, the mux, `thrusters`, `policy_depth_ff`, chosen by the generator, stopped (SIGSTOP, then SIGCONT) for 2 to 30 ms, every 0.1 to 0.4 s: shorter than any `StaleAfter` in the profile |
| `stall-depth_hold` | `depth_hold` stopped for 20, 40, 80, 150 and 300 ms in shuffled order, one stop every 2 s. Its topics' `StaleAfter` is 60 ms (three periods) |
| `stall-nav` | the same on `nav` |

A SIGSTOP is a stand-in for a module that is late or hangs. It is not a lost message:
nothing here drops a single message from a topic, which shared memory does not do.

**What a recording holds per message**: `seq`; `stamp_ns`, the time its writer chose to
give it; `publish_ns`, the library's clock at the publish; the slot flags; and the
references, `{topic, flags, seq}` of each input message
([docs/06](../../docs/06-recorder.md#recording-files-hgr)).

**Experiment 1.** For every pair (output topic, input topic) that some message in the
session references, each output's input message is taken from its reference, and four
times over from times alone:

| Join | The input is | Stands for |
|---|---|---|
| as-of stamp | the newest input stamped at or before the output's stamp | hangar's own `Join=asof:0` ([docs/06](../../docs/06-recorder.md#joins)); a causal join on header stamps |
| nearest stamp | the input whose stamp is nearest the output's, before or after, within half the input's period | an approximate-time synchroniser on header stamps |
| as-of publish | the newest input published at or before the output's publish | a join on a bag's record times |
| nearest publish | the nearest in publish time, within the same tolerance | the same, non-causal |

A join `differs` where it names another message than the reference, or none. Where it
differs, every scalar float field of the input is compared between the two messages.
An output whose reference names a message that is not in the recording (from before it
began) is left out.

Two checks sit beside it. **The same pairs built twice by hangar's own tool**:
`hangar dataset pairs <session> depth_hold` writes the spec of `ctl.depth_hold` with its
`nav.state` by `Join=provenance`; the same spec with `Join=asof:0`; both built by
`hangar dataset build` and compared row by row. Its count must equal `provjoin.py`'s
for that pair, and did in all 25 runs. **The learning loop's own rows**: see the first
finding.

**Experiment 2.** For every pair whose input has a rate, the truth comes from recorded
publish times: at an output's publish, the input *topic* was stale if its newest
message was older than its `StaleAfter`. Outputs within 2 ms of the bound are counted
apart. `flagged` = the output's reference to that input carries `stale` or `absent`.
`stamp would flag` = the output's own `publish_ns - stamp_ns` exceeds the same bound,
which is all a reader of that one message has without references. Then, per stall, the
messages of the topics downstream of the stopped module are sorted by whether the
stopped module's own topic was stale when they were published, and by what they say of
themselves: slot flag bit 0; no chain of references back to that topic (`apart`); or a
chain to it and no flag.

## What was found (2026-12-03)

AMD Ryzen 5 5600H, 12 threads, `performance`, Linux 6.18, at `1b16151` plus this folder.
25 runs, no module failed in any. One run (`stall-nav`, seed 3) began at a load average
of 11.9 left by the run before and its recorder lost one stretch of the 200 Hz topics.

### Against the expectation

- **The learning loop's training rows are joined by time, not by reference.**
  `dataset.depth_ff` joins every part `asof:0` at the anchor `nav.state`
  ([the spec](../../profiles/sim-depth-ff2/datasets/depth_ff.dataset)): its parts are
  downstream of the anchor or unrelated to it, so no reference leads from the anchor to
  them. What the references add is the check afterwards. The policy module, which
  builds its inputs by the same as-of rule and gives its output the anchor's stamp,
  named another `ctl.depth_hold.target` message than its row holds in **3 of 115,547
  ticks** over all five conditions (0 in `quiet`, `delay` and `stall-nav`; 1 in `load`;
  2 in `stall-depth_hold`). **For these rows the join by time loses nothing that
  matters**; the references are what shows it.
- **The quiet machine is the worst case for the as-of join by stamp, not the loaded
  one.** `ctl.depth_hold <- nav.state`: 8.8 % of outputs differ in `quiet`, 0.4 % under
  `load`, 1.5 % under `delay`. Run by run in `quiet`: 0.8, 4.0, 0.5, 17.9 and 20.7 %.
  The rate is set by where two modules' 50 Hz ticks fall against each other, which is
  fixed at start-up and differs from run to run; disturbance moves the ticks apart as
  often as together. So no rate here is a property of the system: it is a draw. (My
  reading of why a quiet machine is worse, not measured: timers due within the same
  moment are woken together, so two modules whose ticks nearly coincide race on every
  tick.)
- **The stale flag bounds the age of a module's direct input, not of the chain.** With
  `nav` stopped, 220 of 1,653 messages of `ctl.wrench` and `thr.cmd` published while
  `nav.state` was past its 60 ms bound carried no flag and did rest, by their
  references, on a `nav.state` message: one 79 ms old at most for `ctl.wrench`, 84 ms
  for `thr.cmd`. Each hop checks its own input's topic at its own publish, so the root
  may be older than its bound by up to a period for each hop behind it.
- **Two outputs computed from a stale input were not flagged, and I do not know why**:
  `sim.thrust <- thr.cmd` in one `delay` run (seed 5), `thr.cmd` 62 and 67 ms old at a
  60 ms bound, of 93,150 outputs of that pair in that condition. The recorder lost
  nothing in that run. Three more runs of the same condition and seed did not show it;
  the session was not kept.

### Experiment 1: by reference against by time

Over all conditions and all module pairs, 1,623,909 outputs with a reference in the
recording:

| Join | names another message | |
|---|---|---|
| as-of stamp | 13,182 (0.81 %) | by pair and run from 0 to 22.7 % |
| as-of publish | 11,141 (0.69 %) | by pair, over a condition's runs, from 0 to 16.8 % |
| nearest stamp | 761,763 (46.9 %) | |
| nearest publish | 762,088 (46.9 %) | |

- **The nearest-in-time join is wrong about half the time**, and for some pairs every
  time (`nav.state <- nav.depth`: 100 % in `quiet`). A module reads the newest message
  at its tick; the nearest stamp is often the next one, which it had not seen. It names
  a message from the output's future in nearly all of its misses.
- **The as-of joins are right where the phases are apart and wrong in bursts where
  they are not.** hangar's modules stamp an output with the time of their tick, taken
  before they read. An input published between the tick and the read is read but
  stamped later (the join names an older one: `ctl.wrench <- ctl.depth_hold`, 2,361 of
  23,262 in `quiet`); an input stamped before the tick but published after the read is
  not read (the join names a newer one: `ctl.depth_hold <- nav.state`, 2,040 of 23,268).
- **Where a module gives its output the input's stamp, the join by stamp is exact.**
  `policy.depth_ff.wrench <- nav.state`: 0 of 115,575 in every condition. That is the
  convention of copying a header stamp through, and it serves one input a message.
- **The difference is one message, and its size is one step of the signal.** Where the
  as-of join differs, `depth_m` is off by a median 3 mm (the topic's own step from one
  message to the next is 3 mm), 22 mm at most; `ctl.depth_hold`'s `heave` by a median
  0.001 of full scale and 0.40 at most, at a step of the depth target.
- hangar's own `Join=provenance` and `Join=asof:0` builds of `ctl.depth_hold` with its
  `nav.state` differ in exactly the rows `provjoin.py` counts: 2,040, 95, 348, 276 and
  236 for the five conditions.

**Where the join by time is as good as references:** pairs whose ticks are well apart
(`thr.cmd <- ctl.wrench`: 0 in four of five conditions); pairs joined on a propagated
stamp; and the learning loop's rows. **Where it is not:** pairs that fall near
coincidence, which cannot be known beforehand, and any nearest-in-time join.

### Experiment 2: stale inputs

- **Every output a module published from a stale direct input was flagged**, in the
  stall conditions: 2,481 of 2,481 (`ctl.depth_hold` and `ctl.depth_hold.target` from a
  stale `nav.state`, 827 each; the policy's output from a stale
  `ctl.depth_hold.target`, 827), with 0 flagged of the 1.15 million published from a
  fresh one. Within 2 ms of the bound 79 more, of which 30 flagged.
- **A reader with the message's times alone could tell none of them**:
  `publish - stamp` was 2.4 ms at most on those outputs. An output's stamp is its own
  tick, or the anchor's (the policy's), whatever the age of another input.
- **The flag travels one hop as the reference does**: all 837 `ctl.wrench` messages
  that reference a flagged `ctl.depth_hold` carry it. `thr.cmd` behind them is neutral
  and names nothing, as [docs/07](../../docs/07-safety.md#the-actuator-gate) says of a
  closed gate.
- **The mux does not pass on a stale `ctl.depth_hold`: it stops using it.** While
  `depth_hold` was stopped, `ctl.wrench` first repeats its last command with the
  reference marked `reused` (346 messages before the bound), then, past the bound,
  carries no reference to it at all (827 of 827) and no flag. A reader sees from the
  message alone that the controller is not behind it.
- **Stalls shorter than the bound flag nothing**: 0 of 1,438 downstream messages in the
  20 and 40 ms stalls.
- After `nav` resumes, `ctl.wrench` is flagged for a tick more (108 messages published
  when `nav.state` was fresh again): it still references the flagged `ctl.depth_hold`
  of the tick before.

## What this does and does not show

- It shows what the modules of this profile did on this machine. The rates of
  experiment 1 depend on tick phases, which differ on every start: five runs a
  condition sample that, they do not bound it.
- It does not show a better-trained model. No model was trained on either kind of row,
  and for the learning loop's rows the two agree.
- A reader of a whole recording who knows the graph can find a stalled topic from
  publish times alone, as this folder's own truth does. What times cannot say is which
  message a module used, and whether it used the stale one or dropped it.
- The policy module had no model, so it sets slot flag bit 0 on every output; its
  reference flags are what was counted.
- `sim.thrust <- thr.cmd` (a 200 Hz reader of a 50 Hz topic) is in the tables and not
  in the totals of experiment 2.
- Not run: the bridge, two machines, the Pi, a module that restarts, a recorder under
  enough load to lose messages by design.
