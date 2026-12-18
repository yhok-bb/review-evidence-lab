"""When can one input reveal both top-k faults? Positions start at zero."""
import unittest
from itertools import product


def outputs(done, k):
    pending = tuple(i for i, finished in enumerate(done) if not finished)
    expected = pending[:k]
    early_cut = tuple(i for i in range(min(k, len(done))) if not done[i])
    return expected, early_cut, pending


def witnesses(n, k):
    for done in product((False, True), repeat=n):
        expected, early, unlimited = outputs(done, k)
        if early != expected and unlimited != expected:
            yield tuple(i for i, finished in enumerate(done) if finished)


class TestBoundary(unittest.TestCase):
    def test_four_to_five(self):
        self.assertEqual(list(witnesses(4, 3)), [])
        self.assertEqual(set(witnesses(5, 3)), {(0,), (1,), (2,)})
        self.assertEqual(outputs((False, True, False, False, False), 3),
                         ((0, 2, 3), (0, 2), (0, 2, 3, 4)))

    def test_minimum_length_for_each_limit(self):
        for k in range(1, 9):
            for n in range(k + 3):
                with self.subTest(k=k, n=n):
                    want = {(i,) for i in range(k)} if n == k + 2 else set()
                    self.assertEqual(set(witnesses(n, k)), want)


if __name__ == "__main__":
    unittest.main()
