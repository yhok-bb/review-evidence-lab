import unittest
from fractions import Fraction
from itertools import combinations
from audit import detect, minimum


class TestAudit(unittest.TestCase):
    def test_every_small_population(self):
        # Direct enumeration, independent of the formula used in audit.py.
        for n in range(9):
            for d in range(n + 1):
                last = Fraction(0)
                for k in range(n + 1):
                    samples = list(combinations(range(n), k))
                    hits = sum(any(i < d for i in draw) for draw in samples)
                    p = detect(n, d, k)
                    self.assertEqual(p, Fraction(hits, len(samples)))
                    self.assertGreaterEqual(p, last)
                    last = p

    def test_threshold(self):
        for d in (1, 2, 5, 95):
            target = Fraction(95, 100)
            k = minimum(95, d, target)
            self.assertLess(detect(95, d, k - 1), target)
            self.assertGreaterEqual(detect(95, d, k), target)

    def test_empty(self):
        self.assertIsNone(minimum(0, 0, Fraction(1, 10)))
        self.assertEqual(minimum(0, 0, Fraction(0)), 0)
        self.assertEqual(detect(95, 0, 95), 0)

    def test_invalid(self):
        for args in [(1, 0, 2), (1, 2, 0), (1, 1, -1), (1, True, 1), (-1, 0, 0)]:
            with self.assertRaises(ValueError):
                detect(*args)
        with self.assertRaises(ValueError):
            minimum(1, 1, Fraction(101, 100))


if __name__ == "__main__":
    unittest.main()
