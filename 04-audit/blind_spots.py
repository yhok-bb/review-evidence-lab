"""Exact audit probabilities with two hidden defects and a uniform sample."""
from fractions import Fraction

Q = Fraction(4, 5)


def detection(total, sample, q=Q):
    """Return hit probabilities for independent and shared misses."""
    if type(total) is not int or type(sample) is not int or total < 2 or not 0 <= sample <= total:
        raise ValueError("sample without replacement from at least two items")
    if not isinstance(q, Fraction) or not 0 <= q <= 1:
        raise ValueError("q must be a Fraction between zero and one")
    one = Fraction(sample, total)  # inclusion of a specific defect
    both = one * Fraction(sample - 1, total - 1)
    return 2 * one * q - both * q**2, (2 * one - both) * q


if __name__ == "__main__":
    for k in (10, 74, 92, 93, 95):
        i, s = detection(95, k)
        print(f"{k:2d}  independent {float(i):.2%}  shared {float(s):.2%}")
