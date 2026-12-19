from fractions import Fraction
from itertools import combinations, product
from unittest import TestCase

from blind_spots import detection


class TestBlindSpots(TestCase):
    def test_enumerate_samples_and_review_outcomes(self):
        # Defects at positions 0 and 1. Each review draw has five outcomes.
        for n in range(2, 9):
            for k in range(n + 1):
                for passes in (0, 1, 4, 5):
                    independent = shared = count = 0
                    for draw in combinations(range(n), k):
                        for a, b in product(range(5), repeat=2):
                            count += 1
                            independent += (0 in draw and a < passes) or (1 in draw and b < passes)
                            shared += (0 in draw or 1 in draw) and a < passes
                    expected = Fraction(independent, count), Fraction(shared, count)
                    self.assertEqual(detection(n, k, Fraction(passes, 5)), expected)

    def test_threshold(self):
        target = Fraction(95, 100)
        rates = [detection(95, k) for k in range(96)]
        self.assertEqual(min(k for k, (p, _) in enumerate(rates) if p >= target), 93)
        self.assertEqual(max(s for _, s in rates), Fraction(4, 5))

    def test_invalid(self):
        for args in [(1, 0), (5, 6), (3, -1), (5, 2, Fraction(6, 5))]:
            with self.assertRaises(ValueError):
                detection(*args)
