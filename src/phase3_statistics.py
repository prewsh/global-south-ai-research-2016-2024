"""Small-sample statistical summaries with the country as the sampling unit."""

import itertools
import math

import numpy as np
from scipy import stats

SEED = 20261212
PERMUTATIONS = 99_999
BOOTSTRAPS = 9_999


def quantiles(values):
    values = values[np.isfinite(values)]
    if len(values) == 0:
        return None, None
    return tuple(float(v) for v in np.quantile(values, [0.025, 0.975]))


def rank_unit(values):
    ranked = stats.rankdata(values, axis=-1)
    centered = ranked - ranked.mean(axis=-1, keepdims=True)
    length = np.linalg.norm(centered, axis=-1, keepdims=True)
    return np.divide(centered, length, out=np.full_like(centered, np.nan), where=length > 0)


def spearman_permutation(x, y, rng):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    a, b = rank_unit(x), rank_unit(y)
    observed = float(np.sum(a * b))
    if not math.isfinite(observed):
        return {"countries": len(x), "spearman_rho": None, "permutation_p": None,
                "ci_low": None, "ci_high": None, "usable_bootstraps": 0}
    indices = np.argsort(rng.random((PERMUTATIONS, len(y))), axis=1)
    permuted = np.sum(b[indices] * a, axis=1)
    exceedances = int(np.count_nonzero(np.abs(permuted) >= abs(observed) - 1e-12))
    bootstrap = rng.integers(len(x), size=(BOOTSTRAPS, len(x)))
    boot_rho = np.sum(rank_unit(x[bootstrap]) * rank_unit(y[bootstrap]), axis=1)
    low, high = quantiles(boot_rho)
    return {
        "countries": len(x), "spearman_rho": observed,
        "permutation_p": (1 + exceedances) / (1 + PERMUTATIONS),
        "ci_low": low, "ci_high": high,
        "usable_bootstraps": int(np.isfinite(boot_rho).sum()),
    }


def convergence(early, recent, rng):
    early, recent = np.log(np.asarray(early)), np.log(np.asarray(recent))
    change = recent - early
    covariance = float(np.dot(early - early.mean(), change - change.mean()))
    slope = covariance / float(np.dot(early - early.mean(), early - early.mean()))
    ix = rng.integers(len(early), size=(BOOTSTRAPS, len(early)))
    a, b = early[ix], recent[ix]
    x = a - a.mean(axis=1, keepdims=True)
    dy = b - a
    denom = np.sum(x * x, axis=1)
    numer = np.sum(x * (dy - dy.mean(axis=1, keepdims=True)), axis=1)
    slopes = np.divide(numer, denom, out=np.full_like(numer, np.nan), where=denom > 0)
    slope_lo, slope_hi = quantiles(slopes)
    sigma_lo, sigma_hi = quantiles(b.std(axis=1, ddof=1) - a.std(axis=1, ddof=1))
    return {
        "beta_log_change_slope": slope, "beta_ci_low": slope_lo, "beta_ci_high": slope_hi,
        "early_sd_log_specialization": float(early.std(ddof=1)),
        "recent_sd_log_specialization": float(recent.std(ddof=1)),
        "change_sd_log_specialization": float(recent.std(ddof=1) - early.std(ddof=1)),
        "change_sd_ci_low": sigma_lo, "change_sd_ci_high": sigma_hi,
        **spearman_permutation(early, change, rng),
    }


def stratified_permutation(rows, measure):
    values = np.asarray([r[measure] for r in rows], dtype=float)
    focal = np.asarray([r["region"] == "Africa" for r in rows])
    strata = sorted({r["income_group"] for r in rows})
    groups = [[i for i, r in enumerate(rows) if r["income_group"] == income] for income in strata]
    choices = [list(itertools.combinations(g, int(focal[g].sum()))) for g in groups]
    n_focal = int(focal.sum())
    n_other = len(rows) - n_focal
    reference = [
        values[list(itertools.chain.from_iterable(indices))].sum() for indices in itertools.product(*choices)
    ]
    scores = np.asarray(reference)
    differences = scores / n_focal - (values.sum() - scores) / n_other
    observed = float(values[focal].mean() - values[~focal].mean())
    center = float(differences.mean())
    p = float(np.mean(np.abs(differences - center) >= abs(observed - center) - 1e-12))
    return len(reference), center, p


def fixed_effect_slope(rows, metric):
    countries = sorted({row["country"] for row in rows})
    years = sorted({row["year"] for row in rows})
    design = np.asarray([
        [
            1.0, float(row["region"] == "Africa") * (row["year"] - 2020),
            *[row["country"] == country for country in countries[1:]],
            *[row["year"] == year for year in years[1:]],
        ]
        for row in rows
    ], dtype=float)
    outcomes = np.asarray([row[metric] for row in rows], dtype=float)
    coeff, _, rank, _ = np.linalg.lstsq(design, outcomes, rcond=None)
    if rank != design.shape[1]:
        raise ValueError(f"Annual fixed-effects design is rank deficient for {metric}.")
    return float(coeff[1])


def panel_jackknife(rows, metric):
    observations = [row for row in rows if row[metric] is not None]
    countries = sorted({row["country"] for row in observations})
    g = len(countries)
    estimate = fixed_effect_slope(observations, metric)
    dropped = np.asarray([
        fixed_effect_slope([row for row in observations if row["country"] != country], metric)
        for country in countries
    ])
    standard_error = float(np.sqrt((g - 1) / g * np.sum((dropped - dropped.mean()) ** 2)))
    critical = float(stats.t.ppf(0.975, df=g - 1))
    return {
        "outcome": metric, "country_years": len(observations), "countries": g,
        "african_countries": len({r["country"] for r in observations if r["region"] == "Africa"}),
        "africa_minus_comparison_slope_per_year": estimate,
        "cluster_jackknife_se": standard_error, "reference_df": g - 1,
        "ci_low": estimate - critical * standard_error,
        "ci_high": estimate + critical * standard_error,
    }
