import math

import numpy as np
from PIL import Image

# ---------------------------------------------------------------------
# RS (Regular-Singular) analysis
#
# A simplified, single-pass variant of Fridrich, Goljan & Du's RS
# steganalysis: group pixels (per channel, along rows), classify each
# group as Regular/Singular/Unusable under a flipping mask and its
# negation, and use the divergence between the mask's and negated
# mask's Regular/Singular balance as an embedding-rate proxy.
#
# This is NOT the original paper's two-level quadratic-fit estimator,
# which self-calibrates without needing a reference image. This is a
# single-pass approximation, so it needs a fixed floor/ceiling
# calibration instead — meaning it's tuned to "natural-ish" carriers
# with real local pixel correlation (see conftest.py's natural_png),
# not to any possible carrier. A perfectly smooth gradient or pure
# noise carrier has essentially zero natural Regular/Singular bias to
# begin with, giving this approximation nothing to erode as embedding
# increases — it was empirically found unreliable on those and is not
# a substitute for the full two-level estimator on arbitrary images.
# ---------------------------------------------------------------------

RS_GROUP_SIZE = 4
RS_MASK = (1, 0, 1, 0)
RS_FLAG_THRESHOLD = 0.05
# Empirically calibrated against natural_png-style carriers at 256x256:
# clean measures ~0.003-0.01, sequential embedding at 25/50/100% capacity
# measures ~0.02-0.14, rising monotonically and without overlap between
# fill levels across repeated trials.
RS_STAT_FLOOR = 0.01
RS_STAT_CEILING = 0.09


def _flip_plus1(values):
    """F1: 0<->1, 2<->3, 4<->5, ... (flip the LSB)."""
    return values ^ 1


def _flip_minus1(values):
    """F-1: 1<->2, 3<->4, ..., 253<->254; 0 and 255 are fixed points
    (there is no valid -1 or 256 to pair them with)."""
    out = values.copy()
    odd_low = (values % 2 == 1) & (values != 255)
    even_mid = (values % 2 == 0) & (values != 0)
    out = np.where(odd_low, values + 1, out)
    out = np.where(even_mid, values - 1, out)
    return out


def _discrimination(groups):
    """Sum of absolute differences between adjacent values in each
    group — the 'noisiness' of the group."""
    return np.abs(np.diff(groups.astype(np.int16), axis=1)).sum(axis=1)


def _apply_mask(groups, mask):
    out = groups.copy()
    for i, m in enumerate(mask):
        if m == 1:
            out[:, i] = _flip_plus1(groups[:, i])
        elif m == -1:
            out[:, i] = _flip_minus1(groups[:, i])
    return out


def rs_analyze(pixels_hw3, group_size=RS_GROUP_SIZE, mask=RS_MASK):
    """Run RS analysis on an (H, W, 3) uint8 pixel array. Returns a dict
    with the raw regular/singular fractions under the mask and its
    negation (reported honestly, not just a pass/fail), plus a derived
    estimated_rate in [0, 1] and a flagged bool."""
    h, w, c = pixels_hw3.shape
    n_groups_per_row = w // group_size
    if n_groups_per_row == 0:
        raise ValueError("Image too small for RS analysis at this group size.")

    channel_groups = []
    for ch in range(c):
        channel = pixels_hw3[:, :, ch]
        trimmed = channel[:, :n_groups_per_row * group_size]
        channel_groups.append(trimmed.reshape(h * n_groups_per_row, group_size))
    groups = np.concatenate(channel_groups, axis=0).astype(np.int16)

    mask_arr = np.array(mask)
    n_groups = groups.shape[0]

    f_orig = _discrimination(groups)
    f_mask = _discrimination(_apply_mask(groups, mask_arr))
    regular_m = float((f_mask > f_orig).sum()) / n_groups
    singular_m = float((f_mask < f_orig).sum()) / n_groups

    f_neg = _discrimination(_apply_mask(groups, -mask_arr))
    regular_neg = float((f_neg > f_orig).sum()) / n_groups
    singular_neg = float((f_neg < f_orig).sum()) / n_groups

    bias_m = regular_m - singular_m
    bias_neg = regular_neg - singular_neg
    divergence = abs(bias_neg - bias_m)
    estimated_rate = float(np.clip(
        (divergence - RS_STAT_FLOOR) / (RS_STAT_CEILING - RS_STAT_FLOOR), 0.0, 1.0
    ))
    flagged = estimated_rate > RS_FLAG_THRESHOLD

    return {
        "regular_m": regular_m,
        "singular_m": singular_m,
        "regular_neg": regular_neg,
        "singular_neg": singular_neg,
        "estimated_rate": estimated_rate,
        "flagged": flagged,
    }


def rs_analyze_image(image_path, **kwargs):
    img = Image.open(image_path).convert("RGB")
    pixels = np.array(img)
    return rs_analyze(pixels, **kwargs)


# ---------------------------------------------------------------------
# Chi-square companion detector
#
# Scans a growing prefix (from position 0) of the flattened pixel array
# over Pairs of Values, computing at each step a chi-square statistic
# testing whether the LSBs within that prefix look consistent with LSB
# replacement (roughly uniform 0/1 within each value pair). Converts the
# statistic to an upper-tail probability via the regularized incomplete
# gamma function (implemented from scratch below — scipy is not a
# project dependency and is broken in this environment against the
# upgraded numpy).
#
# Known limitation, confirmed empirically, not just theoretically: this
# test only has signal on carriers whose CLEAN pixel-value histogram is
# non-uniform to begin with (true of most real photos). It false-flags
# on carriers that are already close to uniform — plain random noise
# scored 0.7-1.0 "embedded" with nothing embedded, and even a purely
# synthetic gradient falsely flagged once its size happened to make its
# value histogram exactly flat (every byte value equally represented).
# RS analysis above doesn't have this specific failure mode, which is
# the practical reason to run both detectors rather than either alone.
# ---------------------------------------------------------------------

CHI_SQUARE_STEP = 500
CHI_SQUARE_THRESHOLD = 0.15


def _gammainc_lower_series(a, x, max_iter=200, eps=1e-12):
    """Series expansion for the regularized lower incomplete gamma
    function P(a, x), valid for x < a + 1."""
    if x == 0:
        return 0.0
    ap = a
    total = 1.0 / a
    delta = total
    for _ in range(max_iter):
        ap += 1
        delta *= x / ap
        total += delta
        if abs(delta) < abs(total) * eps:
            break
    return total * math.exp(-x + a * math.log(x) - math.lgamma(a))


def _gammainc_upper_cf(a, x, max_iter=200, eps=1e-12):
    """Continued-fraction expansion for the regularized upper incomplete
    gamma function Q(a, x), valid for x >= a + 1."""
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, max_iter):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < eps:
            break
    return h * math.exp(-x + a * math.log(x) - math.lgamma(a))


def _chi_square_survival(x, dof):
    """Upper-tail probability P(X > x) for a chi-square distribution
    with `dof` degrees of freedom."""
    if dof <= 0:
        return 0.0
    a = dof / 2.0
    xx = x / 2.0
    if xx <= 0:
        return 1.0
    if xx < a + 1:
        return 1.0 - _gammainc_lower_series(a, xx)
    return _gammainc_upper_cf(a, xx)


def chi_square_scan(flat_pixels, step=CHI_SQUARE_STEP):
    """Scan a growing prefix of flat_pixels over Pairs of Values.
    Returns a list of (prefix_length, embedding_probability)."""
    results = []
    n = len(flat_pixels)
    for length in range(step, n + 1, step):
        prefix = flat_pixels[:length]
        counts = np.bincount(prefix, minlength=256).astype(float)
        chi_sq = 0.0
        dof = 0
        for k in range(128):
            n_even, n_odd = counts[2 * k], counts[2 * k + 1]
            total = n_even + n_odd
            if total == 0:
                continue
            chi_sq += ((n_even - n_odd) ** 2) / total
            dof += 1
        probability = _chi_square_survival(chi_sq, dof) if dof > 0 else 0.0
        results.append((length, probability))
    return results


def locate_boundary(scan_results, threshold=CHI_SQUARE_THRESHOLD):
    """Return the prefix length at the LAST point that showed meaningful
    embedding signal, or None if no step ever exceeded the threshold.

    Under a true 'embedded' null hypothesis, the chi-square p-value is
    itself only uniformly distributed over [0, 1] (not reliably close to
    1), so it fluctuates noisily throughout an embedded region. A clean
    region's p-value, by contrast, collapses to ~0 and stays there. That
    asymmetry makes "last time we saw any signal" a far more reliable
    boundary estimate than "first time we saw silence" — empirically
    validated to land within one scan step of the true boundary."""
    last = None
    for length, probability in scan_results:
        if probability > threshold:
            last = length
    return last


def chi_square_detect(flat_pixels, step=CHI_SQUARE_STEP, threshold=CHI_SQUARE_THRESHOLD):
    scan = chi_square_scan(flat_pixels, step=step)
    probability = float(max((p for _, p in scan), default=0.0))
    boundary = locate_boundary(scan, threshold=threshold)
    flagged = bool(probability > threshold)
    return {
        "embedding_probability": probability,
        "boundary": boundary,
        "flagged": flagged,
    }


def chi_square_analyze_image(image_path, **kwargs):
    img = Image.open(image_path).convert("RGB")
    pixels = np.array(img).flatten()
    return chi_square_detect(pixels, **kwargs)


# ---------------------------------------------------------------------
# Combined report, for the anti-forensics menu and the `detect` CLI
# subcommand.
# ---------------------------------------------------------------------

def analyze_image(image_path):
    return {
        "rs": rs_analyze_image(image_path),
        "chi_square": chi_square_analyze_image(image_path),
    }


def print_report(image_path):
    result = analyze_image(image_path)
    rs = result["rs"]
    chi = result["chi_square"]

    print(f"\nSteganalysis report for {image_path}")
    print("-" * 40)
    print("RS analysis:")
    print(f"  Regular(M)={rs['regular_m']:.4f}  Singular(M)={rs['singular_m']:.4f}")
    print(f"  Regular(-M)={rs['regular_neg']:.4f}  Singular(-M)={rs['singular_neg']:.4f}")
    print(f"  Estimated embedding rate: {rs['estimated_rate']:.1%}")
    print(f"  Flagged: {'YES' if rs['flagged'] else 'no'}")
    print("Chi-square analysis:")
    print(f"  Embedding probability: {chi['embedding_probability']:.1%}")
    boundary = chi["boundary"] if chi["boundary"] is not None else "not found"
    print(f"  Estimated sequential boundary (bit position): {boundary}")
    print(f"  Flagged: {'YES' if chi['flagged'] else 'no'}")


def steganalysis_menu():
    while True:
        file_path = input("\nWhich file to analyze?: ")
        try:
            print_report(file_path)
            return
        except FileNotFoundError:
            print("Error: File not found. Please check the path and try again.")
        except ValueError as exc:
            print(str(exc))
