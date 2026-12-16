"""Exhaustive example: four ordered items, each either complete or pending."""
from itertools import combinations

ITEMS = "ABCD"
LIMIT = 3
CASES = tuple(
    frozenset(done)
    for count in range(len(ITEMS) + 1)
    for done in combinations(ITEMS, count)
)


def oracle(done):
    """Specification: return the first three pending IDs, in priority order."""
    return "".join(item for item in ITEMS if item not in done)[:LIMIT]


def cut_first(done):
    return "".join(item for item in ITEMS[:LIMIT] if item not in done)


def no_limit(done):
    return "".join(item for item in ITEMS if item not in done)


def weak_check(done, actual):
    return len(actual) <= LIMIT and all(item not in done for item in actual)


def failures(implementation, check):
    return {case for case in CASES if not check(case, implementation(case))}


def exact_check(done, actual):
    return oracle(done) == actual


def minimum_pairs():
    """Pairs that detect both selected faults when checking exact output."""
    a = failures(cut_first, exact_check)
    b = failures(no_limit, exact_check)
    return [(x, y) for x, y in combinations(CASES, 2) if {x, y} & a and {x, y} & b]


if __name__ == "__main__":
    print("done  expected  cut_first  no_limit")
    for done in CASES:
        cells = ("".join(sorted(done)), oracle(done), cut_first(done), no_limit(done))
        print("  ".join(f"{cell or '-':8}" for cell in cells))
    print("Detected failures out of", len(CASES))
    for implementation in (cut_first, no_limit):
        for check in (weak_check, exact_check):
            print(implementation.__name__, check.__name__, len(failures(implementation, check)))
    print("Pairs detecting both faults:", len(minimum_pairs()))
