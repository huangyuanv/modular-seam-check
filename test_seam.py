# SPDX-License-Identifier: GPL-3.0-or-later
import math
import random
import unittest
import modular_seam_check as c

straight = [(0., 0., 0.), (0., 1., 0.)]


class ProfileTest(unittest.TestCase):
    def test_order(self):
        self.assertEqual(c.order_chain([7, 2, 1, 8], [(8, 7), (1, 7), (1, 2), (1, 22)]), [2, 1, 7, 8])

    def test_isolated(self):
        with self.assertRaises(ValueError):
            c.order_chain([0, 1, 2], [(1, 2)])

    def test_branch(self):
        with self.assertRaises(ValueError):
            c.order_chain(range(4), [(0, 1), (0, 2), (0, 3)])

    def test_loop(self):
        with self.assertRaises(ValueError):
            c.order_chain(range(3), [(0, 1), (1, 2), (2, 0)])

    def test_chain_plus_ring(self):
        with self.assertRaises(ValueError):
            c.order_chain(range(5), [(0, 1), (2, 3), (3, 4), (4, 2)])

    def test_collapsed(self):
        with self.assertRaises(ValueError):
            c.compare(straight, [straight[0]] * 2)

    def test_invalid(self):
        for tol, units in [(0, 0), (-1., 1), (math.nan, 1), (1, math.inf)]:
            with self.assertRaises(ValueError):
                c.compare(straight, straight, tol, units)
        with self.assertRaises(ValueError):
            c.compare(straight, [straight[0], (0, math.nan, 0)])

    def test_mismatch_between_endpoints(self):
        r = c.compare(straight, [straight[1], (0., .5, .01), straight[0]], 1.)
        self.assertFalse(r["passed"])
        self.assertTrue(r["reversed_input"])
        self.assertAlmostEqual(r["peak_mm"], 10)
        self.assertAlmostEqual(r["position"], .5)

    def test_direction_and_density(self):
        r = c.compare(straight, [straight[1], (0., .3, 0.), (0., .1, 0.), straight[0]])
        self.assertTrue(r["passed"])
        self.assertLess(r["peak_mm"], 1e-9)

    def test_threshold_and_units(self):
        line = [(0.03, 0., .04), (.03, 1., .04)]
        self.assertTrue(c.compare(straight, line, 50.)["passed"])
        self.assertFalse(c.compare(straight, line, 49.999)["passed"])
        self.assertAlmostEqual(c.compare(straight, line, 1., .01)["peak_mm"], .5)

    def test_against_dense_sampling(self):
        gen = random.Random(127)
        for case in range(60):
            a, b = [[(gen.uniform(-.3, .3), i / n, gen.uniform(-.3, .3))
                     for i in range(n + 1)] for n in (3, 5)]
            result = c.compare(a, b)
            self.assertAlmostEqual(result["peak_mm"], c.compare(b, a)["peak_mm"], places=8)
            seq = b[::-1] if result["reversed_input"] else b
            s, t = c.knots(a), c.knots(seq)
            peak = max(1000 * math.dist(c.at(a, s, i / 1000), c.at(seq, t, i / 1000))
                       for i in range(1001))
            self.assertLessEqual(peak, result["peak_mm"] + 1e-8)
            # A Lipschitz bound from the total lengths of both curves.
            bound = .5 * sum(math.dist(p, q) for line in (a, b)
                             for p, q in zip(line, line[1:]))
            self.assertLessEqual(result["peak_mm"] - peak, bound + 1e-7)


if __name__ == "__main__":
    unittest.main()
