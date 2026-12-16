import unittest

import top_k as k


class TestOracle(unittest.TestCase):
    def test_truth_table(self):
        # Expected outputs written independently, in CASES order.
        self.assertEqual(len(set(k.CASES)), 16)
        self.assertEqual([k.oracle(case) for case in k.CASES], [
            "ABC", "BCD", "ACD", "ABD", "ABC", "CD", "BD", "BC",
            "AD", "AC", "AB", "D", "C", "B", "A", "",
        ])

    def test_weak_check(self):
        self.assertTrue(k.weak_check(set(), ""))
        self.assertTrue(k.weak_check(set(), "CBA"))
        self.assertEqual(k.failures(k.cut_first, k.weak_check), set())
        self.assertEqual(k.failures(k.no_limit, k.weak_check), {frozenset()})

    def test_exact_check(self):
        early = k.failures(k.cut_first, k.exact_check)
        late = k.failures(k.no_limit, k.exact_check)
        self.assertEqual(early, set(map(frozenset, ("A", "B", "C", "AB", "AC", "BC", "ABC"))))
        self.assertEqual(late, {frozenset()})
        self.assertFalse(early & late)
        self.assertEqual(len(k.minimum_pairs()), 7)
        self.assertIn((frozenset(), frozenset("B")), k.minimum_pairs())


if __name__ == "__main__":
    unittest.main()
