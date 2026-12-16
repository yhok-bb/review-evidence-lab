"""Exact detection probability for a simple random audit without replacement."""
from argparse import ArgumentParser
from fractions import Fraction
from math import comb


def detect(total: int, defects: int, sample: int) -> Fraction:
    """At least one hidden defect is drawn, assuming perfect detection on review."""
    if any(type(n) is not int or n < 0 for n in (total, defects, sample)):
        raise ValueError("counts must be non-negative integers")
    if max(defects, sample) > total:
        raise ValueError("defects and sample must not exceed total")
    return 1 - Fraction(comb(total - defects, sample), comb(total, sample))


def minimum(total: int, defects: int, target: Fraction):
    """Smallest qualifying sample, or None if even a census cannot qualify."""
    if not 0 <= target <= 1:
        raise ValueError("target must be between 0 and 1")
    if detect(total, defects, total) < target:
        return None
    lo, hi = 0, total
    while lo < hi:
        mid = (lo + hi) // 2
        if detect(total, defects, mid) < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name, default in (("total", 95), ("defects", 2), ("sample", 10)):
        parser.add_argument("--" + name, default=default, type=int)
    parser.add_argument("--target", default="0.95", help="desired probability from 0 to 1")
    args = parser.parse_args()
    try:
        p = detect(args.total, args.defects, args.sample)
        target = Fraction(args.target)
        needed = minimum(args.total, args.defects, target)
    except (ValueError, ZeroDivisionError) as exc:
        parser.error(str(exc))
    print(f"At least one found: {p} ({float(p):.2%})")
    print(f"None found: {1-p} ({float(1-p):.2%})")
    print(f"Minimum sample for {float(target):.2%} detection: {needed if needed is not None else 'unreachable'}")
