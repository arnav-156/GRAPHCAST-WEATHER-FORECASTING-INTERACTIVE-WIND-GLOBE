"""Statistics over start dates.

A start date is one experiment. The 65,160 grid points of a map are strongly
correlated and are never counted as separate samples.
"""
import numpy as np

RESAMPLES = 2_000
MIN_CASES = 8  # with fewer, some resamples have almost no spread and the interval explodes


def _interval(x: np.ndarray, level=0.95) -> tuple[float, float]:
    """Bootstrap-t interval of the mean: resampled t statistics, good at small n and with skewed data."""
    if len(x) < MIN_CASES:
        return float("nan"), float("nan")
    if np.ptp(x) < 1e-12 * max(1.0, abs(x).max()):  # no spread, nothing to resample
        return float(x.mean()), float(x.mean())
    rng = np.random.default_rng(0)
    draws = x[rng.integers(0, len(x), (RESAMPLES, len(x)))]
    spread = draws.std(axis=1, ddof=1)
    ok = spread > 0
    t = (draws.mean(axis=1)[ok] - x.mean()) / (spread[ok] / len(x) ** 0.5)
    low, high = np.quantile(t, [(1 + level) / 2, (1 - level) / 2])
    se = x.std(ddof=1) / len(x) ** 0.5
    return float(x.mean() - low * se), float(x.mean() - high * se)


def summary(x: np.ndarray) -> dict:
    x = np.asarray(x, "f8")
    q25, median, q75 = np.quantile(x, [0.25, 0.5, 0.75])
    low, high = _interval(x)
    return {"n": len(x), "mean": float(x.mean()), "median": float(median),
            "std": float(x.std(ddof=1)) if len(x) > 1 else float("nan"),
            "q25": float(q25), "q75": float(q75), "min": float(x.min()), "max": float(x.max()),
            "ci_low": low, "ci_high": high}


def compare(model: np.ndarray, baseline: np.ndarray) -> dict:
    """Paired by start date: negative means the model has the smaller error."""
    d = np.asarray(model, "f8") - np.asarray(baseline, "f8")
    return {**summary(d), "wins": int((d < 0).sum())}
