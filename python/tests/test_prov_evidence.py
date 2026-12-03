# SPDX-License-Identifier: GPL-3.0-or-later
"""bench/prov-evidence/provjoin.py on recordings made up by hand.

The joins by time and the counts of bench/prov-evidence (its README is the
protocol) are checked here on fixed-step models, where what each module read
is known by construction: no manager, no clock, nothing that can be late.

The model: a producer publishes every P; a consumer ticks every P at a phase
of its own, takes its stamp at the tick (as hangar's modules do: the stamp is
the tick's time), reads the newest message published by `read` after the
tick, and publishes `publish` after it. Which message it read is the
reference; the joins by time see the stamps and the publish times alone.
"""
import os
import sys
import unittest

try:
    import numpy
    HAVE_NUMPY = True
except ImportError:  # pragma: no cover
    HAVE_NUMPY = False

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bench", "prov-evidence"))

MS = 1_000_000
IN_ID, MID_ID = 7, 9


def topic(n):
    dt = numpy.dtype([("seq", "<u8"), ("stamp_ns", "<u8"), ("publish_ns", "<u8"), ("n_inputs", "<u4"),
                      ("flags", "<u4"), ("gap", "<u8"),
                      ("inputs", [("topic_id", "<u4"), ("flags", "<u4"), ("seq", "<u8")], (4,)),
                      ("x", "<f4"), ("vec", "<f4", (3,)), ("count", "<u4")])
    return numpy.zeros(n, dt)


def producer(n, period, stamp_to_publish, first_seq=100, t0=1000 * MS):
    a = topic(n)
    a["seq"] = first_seq + numpy.arange(n)
    a["stamp_ns"] = t0 + numpy.arange(n) * period
    a["publish_ns"] = a["stamp_ns"] + stamp_to_publish
    a["x"] = numpy.arange(n) * 0.5
    return a


def consumer(inp, n, period, phase, read, publish, inp_id=IN_ID, t0=1000 * MS, stale_after=None, flag=True):
    """Ticks at t0 + phase + k*period; reads the newest input published by
    tick + read; records it as its reference, `reused` when it is the one of
    the tick before, `stale` (and the slot flag) when the topic's newest
    message is older than stale_after at the read, if `flag`."""
    a = topic(n)
    pin = inp["publish_ns"].astype(numpy.int64)
    last = -1
    for k in range(n):
        tick = t0 + phase + k * period
        j = int(numpy.searchsorted(pin, tick + read, side="right")) - 1
        a["seq"][k] = k + 1
        a["stamp_ns"][k] = tick
        a["publish_ns"][k] = tick + publish
        if j >= 0:
            f = 1 if j == last else 0
            if stale_after is not None and flag and tick + read - pin[j] > stale_after:
                f |= 2
                a["flags"][k] |= 1
            a["n_inputs"][k] = 1
            a["inputs"][k][0] = (inp_id, f, inp["seq"][j])
            last = j
    return a


@unittest.skipUnless(HAVE_NUMPY, "numpy is not installed")
class Joins(unittest.TestCase):
    def setUp(self):
        import provjoin
        self.pj = provjoin

    def test_by_reference(self):
        inp = producer(10, 20 * MS, 0)
        out = topic(4)
        out["n_inputs"] = [1, 0, 1, 2]
        out["inputs"][0][0] = (IN_ID, 0, 103)
        out["inputs"][1][0] = (IN_ID, 0, 104)       # beyond n_inputs: not a reference
        out["inputs"][2][0] = (IN_ID, 1, 50)        # from before the recording
        out["inputs"][3][0] = (MID_ID, 0, 105)      # another topic first
        out["inputs"][3][1] = (IN_ID, 2, 109)
        idx, flags = self.pj.by_reference(out, inp, IN_ID)
        self.assertEqual(idx.tolist(), [3, -1, -2, 9])
        self.assertEqual(flags.tolist(), [0, 0, 1, 2])
        idx, _ = self.pj.by_reference(out, inp[:0], IN_ID)
        self.assertEqual(idx.tolist(), [-2, -1, -2, -2])
        idx, _ = self.pj.by_reference(out[:0], inp, IN_ID)
        self.assertEqual(len(idx), 0)

    def test_asof_and_nearest(self):
        t_in = numpy.array([100, 200, 300], numpy.int64)
        t_out = numpy.array([50, 100, 149, 150, 151, 299, 300, 1000], numpy.int64)
        self.assertEqual(self.pj.asof(t_in, t_out).tolist(), [-1, 0, 0, 0, 0, 1, 2, 2])
        # A tie goes to the earlier; past the tolerance there is none.
        self.assertEqual(self.pj.nearest(t_in, t_out, 60).tolist(), [0, 0, 0, 0, 1, 2, 2, -1])
        self.assertEqual(self.pj.nearest(t_in, t_out, 10).tolist(), [-1, 0, -1, -1, -1, 2, 2, -1])
        self.assertEqual(self.pj.nearest(t_in[:0], t_out, 10).tolist(), [-1] * 8)

    def test_a_stamp_of_zero_joins_by_publish_time(self):
        a = producer(3, 20 * MS, 5 * MS)
        a["stamp_ns"][1] = 0
        self.assertEqual(self.pj.times(a, "stamp").tolist(),
                         [1000 * MS, 1025 * MS, 1040 * MS])
        self.assertEqual(self.pj.times(a, "publish").tolist(), [1005 * MS, 1025 * MS, 1045 * MS])

    def test_phases_apart_every_as_of_join_agrees(self):
        # The consumer ticks 8 ms after the producer published: nothing races.
        inp = producer(200, 20 * MS, 1 * MS)
        out = consumer(inp, 150, 20 * MS, phase=9 * MS, read=0, publish=1 * MS)
        r = self.pj.pair_report(out, inp, IN_ID, 50000)
        self.assertEqual(r["with_reference"], 150)
        self.assertEqual(r["reused"], 0)
        for m in ("asof_stamp", "asof_publish", "nearest_stamp", "nearest_publish"):
            self.assertEqual(r["by_time"][m]["differ"], 0, m)

    def test_the_stamp_is_before_the_read(self):
        # The input is stamped and published 0.3 ms after the consumer's tick,
        # and the consumer reads 0.5 ms after its tick: it read a message
        # stamped after its own stamp. By stamp the join is one message old,
        # every tick; by publish time it is right.
        inp = producer(200, 20 * MS, 0)
        out = consumer(inp, 150, 20 * MS, phase=20 * MS - 300_000, read=500_000, publish=600_000)
        r = self.pj.pair_report(out, inp, IN_ID, 50000)
        s = r["by_time"]["asof_stamp"]
        self.assertEqual((s["differ"], s["older"], s["newer"], s["off_max"]), (150, 150, 0, 1))
        self.assertEqual(r["by_time"]["asof_publish"]["differ"], 0)
        self.assertAlmostEqual(s["values"]["x"]["max"], 0.5)
        self.assertAlmostEqual(s["values"]["x"]["step"], 0.5)
        self.assertEqual(sorted(s["values"]), ["x"])          # scalar float fields alone

    def test_the_input_is_published_after_it_is_stamped(self):
        # The input is stamped 0.2 ms before the consumer's tick and published
        # 0.5 ms after its stamp; the consumer reads at its tick. It read the
        # message before; by stamp the join names the one it could not have.
        inp = producer(200, 20 * MS, 500_000)
        out = consumer(inp, 150, 20 * MS, phase=20 * MS + 200_000, read=0, publish=100_000)
        r = self.pj.pair_report(out, inp, IN_ID, 50000)
        s = r["by_time"]["asof_stamp"]
        self.assertEqual((s["differ"], s["newer"], s["older"]), (150, 150, 0))
        self.assertEqual(r["by_time"]["asof_publish"]["differ"], 0)

    def test_nearest_names_a_message_from_the_future(self):
        # The consumer ticks 15 ms after the input: the next input, 5 ms
        # later, is nearer than the one it read.
        inp = producer(200, 20 * MS, 0)
        out = consumer(inp, 150, 20 * MS, phase=15 * MS, read=0, publish=100_000)
        r = self.pj.pair_report(out, inp, IN_ID, 50000)
        self.assertEqual(r["by_time"]["asof_stamp"]["differ"], 0)
        n = r["by_time"]["nearest_stamp"]
        self.assertEqual((n["differ"], n["newer"]), (150, 150))

    def test_a_faster_consumer_reuses(self):
        inp = producer(100, 20 * MS, 0)
        out = consumer(inp, 150, 10 * MS, phase=5 * MS, read=0, publish=100_000)
        r = self.pj.pair_report(out, inp, IN_ID, 50000)
        self.assertEqual(r["reused"], 75)
        self.assertEqual(r["by_time"]["asof_stamp"]["differ"], 0)

    def test_stale_input_flagged_and_not(self):
        # The input stops after 50 messages; the consumer goes on for 50 ticks.
        inp = producer(50, 20 * MS, 0)
        bound = 60 * MS
        flagged = consumer(inp, 100, 20 * MS, phase=5 * MS, read=0, publish=100_000, stale_after=bound)
        r = self.pj.stale_report(flagged, inp, IN_ID, bound)
        # The last input is at 980 ms after t0; the ticks from 1005 ms on find it 25, 45, 65, ... ms old.
        self.assertEqual(r["stale"], 48)
        self.assertEqual((r["stale_flagged"], r["stale_unflagged"], r["stale_slot_flag"]), (48, 0, 48))
        self.assertEqual((r["fresh"], r["fresh_flagged"], r["at_the_bound"]), (52, 0, 0))
        # Its own stamp is its tick: 0.1 ms before its publish, whatever the input's age.
        self.assertEqual(r["stamp_would_flag"], 0)
        self.assertAlmostEqual(r["stale_publish_minus_stamp_max_ms"], 0.1)
        silent = consumer(inp, 100, 20 * MS, phase=5 * MS, read=0, publish=100_000, stale_after=bound, flag=False)
        r = self.pj.stale_report(silent, inp, IN_ID, bound)
        self.assertEqual((r["stale"], r["stale_flagged"], r["stale_unflagged"]), (48, 0, 48))

    def test_at_the_bound_is_counted_apart(self):
        inp = producer(50, 20 * MS, 0)
        out = consumer(inp, 60, 20 * MS, phase=0, read=0, publish=0, stale_after=60 * MS)
        r = self.pj.stale_report(out, inp, IN_ID, 60 * MS)
        # Ages 0 (x50), 20, 40, 60 (the bound itself), 80, ...
        self.assertEqual((r["at_the_bound"], r["at_the_bound_flagged"]), (1, 0))
        self.assertEqual(r["stale"], 7)
        self.assertEqual(r["stale_unflagged"], 0)

    def test_outputs_before_the_first_input_are_left_out(self):
        inp = producer(10, 20 * MS, 0, t0=2000 * MS)
        out = topic(3)
        out["seq"] = [1, 2, 3]
        out["publish_ns"] = [1500 * MS, 2005 * MS, 2025 * MS]
        out["stamp_ns"] = out["publish_ns"]
        out["n_inputs"] = 1
        out["inputs"][:, 0] = [(IN_ID, 0, 1), (IN_ID, 0, 100), (IN_ID, 0, 101)]
        r = self.pj.stale_report(out, inp, IN_ID, 60 * MS)
        self.assertEqual((r["outputs_with_reference"], r["stale"], r["fresh"]), (2, 0, 2))

    def test_the_flag_travels(self):
        inp = producer(50, 20 * MS, 0)
        mid = consumer(inp, 100, 20 * MS, phase=5 * MS, read=0, publish=100_000, stale_after=60 * MS)
        down = consumer(mid, 100, 20 * MS, phase=6 * MS, read=0, publish=100_000, inp_id=MID_ID)
        # The downstream module passes the flag of what it read on, but for five messages.
        idx, _ = self.pj.by_reference(down, mid, MID_ID)
        carry = (mid["flags"][numpy.maximum(idx, 0)] & 1) != 0
        down["flags"] = numpy.where(carry, 1, 0)
        r = self.pj.transitive_report(down, mid, MID_ID)
        self.assertEqual((r["reference_flagged_message"], r["and_carry_the_flag"], r["and_do_not"]), (48, 48, 0))
        down["flags"][-5:] = 0
        r = self.pj.transitive_report(down, mid, MID_ID)
        self.assertEqual((r["and_carry_the_flag"], r["and_do_not"]), (43, 5))


if __name__ == "__main__":
    unittest.main()
