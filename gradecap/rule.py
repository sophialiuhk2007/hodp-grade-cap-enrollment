"""The "20% + 4" rule as arithmetic.

Adopted by the FAS faculty (ballot 458-201, announced 20 May 2026), in force
from Fall 2027. Motion item 3: instructors "may award A grades to at most 20
percent of the final undergraduate letter-graded course enrollment plus 4, with
other letter grades, including A-, not subject to a limit."

  * The base is UNDERGRADUATE enrollment, so class size here is the UGrad column.
  * Only flat A's are capped; A- is unlimited.
  * The text does not say how to round a non-integer 0.20n + 4. Floor is the
    default here; rounding to nearest is reported as a sensitivity check.
"""
import numpy as np
import pandas as pd

CAP_PCT = 0.20
CAP_FLAT = 4

# The grading committee's own estimate of the College-wide effective cap, from
# the February 2026 proposal: "...would likely increase the overall percentage
# of A's from a nominal cap of 20% to an effective proportion of about 34%."
COMMITTEE_ESTIMATE_PCT = 34


def allowed_A(n, rounding="floor"):
    """Number of A grades permitted in a class of n undergraduates (never more than n)."""
    n = np.asarray(n, dtype=float)
    raw = CAP_PCT * n + CAP_FLAT
    val = np.floor(raw) if rounding == "floor" else np.floor(raw + 0.5)
    return np.minimum(val, n)


def allowed_rate(n, rounding="floor"):
    """Share of a class of n that may receive an A (1.0 for n <= 5)."""
    n = np.asarray(n, dtype=float)
    return np.where(n > 0, allowed_A(n, rounding) / np.maximum(n, 1), np.nan)


def binding_n(rounding="floor"):
    """Largest class size at which everyone may receive an A."""
    n = 1
    while allowed_A(n + 1, rounding) >= n + 1:
        n += 1
    return n


def cap_curve(max_n=800, rounding="floor"):
    n = np.arange(1, max_n + 1)
    return pd.DataFrame({"class_size": n,
                         "a_grades_allowed": allowed_A(n, rounding).astype(int),
                         "allowed_pct": 100 * allowed_rate(n, rounding)})
