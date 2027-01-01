"""Run: python tests.py"""
import unittest

from attention import Attention, career, mmss
from gaze import DEFAULT_GAIN, Calibration, Features, classify, fit_gain, screen_zone


def run(a, label, start, ms, step=100):
    for t in range(start, start + ms + 1, step):
        a.step(label, t)
    return start + ms


class AttentionTest(unittest.TestCase):
    def test_short_glance_is_ignored(self):
        a = Attention((5, 15, 30))
        t = run(a, "screen", 0, 5000)
        t = run(a, "away", t, 500)
        run(a, "screen", t, 2000)
        self.assertEqual([s.state for s in a.segs], ["screen"])
        self.assertEqual(a.focus, 7500)

    def test_levels_and_recovery(self):
        a = Attention((2, 5, 9))
        t = run(a, "screen", 0, 3000)
        for ms, level in ((2000, 0), (1000, 1), (3000, 2), (4000, 3)):
            t = run(a, "away", t, ms)
            self.assertEqual(a.level, level)
        run(a, "notes", t, 1000)
        self.assertEqual((a.level, a.away_ms), (0, 0))
        self.assertEqual([l.level for l in a.lapses], [3])
        self.assertAlmostEqual(sum(s.ms for s in a.segs), a.total)

    def test_break_is_not_counted(self):
        a = Attention((2, 5, 9))
        t = run(a, "screen", 0, 1000)
        a.suspend(t + 60000)
        run(a, "screen", t + 60000, 1000)
        self.assertEqual(a.total, 2000)

    def test_career(self):
        self.assertEqual(career(0)[0], "Hopeful applicant")
        self.assertEqual(career(10 * 60000), ("Intern who fetches coffee", .5))
        self.assertEqual(career(60000, demo=True), ("Nobel Prize winner", 1.0))
        self.assertEqual(mmss(125999), "02:05")


class GazeTest(unittest.TestCase):
    def test_gain_is_recovered(self):
        s = [Features(y, 0, -y / 200, 0, .3) for y in range(-20, 21)]
        self.assertAlmostEqual(fit_gain(s), 200)
        self.assertEqual(fit_gain(s[:5]), DEFAULT_GAIN)
        self.assertEqual(fit_gain([Features(0, 0, 0, 0, .3)] * 20), DEFAULT_GAIN)

    def test_zones(self):
        cal = Calibration(140, screen_zone([(-10, -5), (10, 5)]), (0, -25))
        self.assertEqual(cal.screen, (-17, 17, -11, 11))
        for x, y, expected in ((0, 0, "screen"), (0, -25, "notes"), (40, 0, "away")):
            self.assertEqual(classify(Features(x, y, 0, 0, .3), cal), expected)
        self.assertEqual(classify(None, cal), "away")


if __name__ == "__main__":
    unittest.main()
