"""Fixed-effect OLS with country-cluster CR2 and contrast-specific inference."""

from dataclasses import dataclass
from math import log, log1p

import numpy as np
from scipy.stats import t

REGIONS = ("Africa", "Asia", "Latin America")
Y_LEVEL = "log_research_intensity"
Y_DIFFERENCE = "delta_log_research_intensity"
GDP_LEVEL = "log_real_gdp_per_capita_ppp"
GDP_DIFFERENCE = "delta_log_real_gdp_per_capita_ppp"
GNI_LEVEL = "log_real_gni_per_capita"
GNI_DIFFERENCE = "delta_log_real_gni_per_capita"


def fixed_columns(rows, name):
    levels = sorted({row[name] for row in rows})
    return [np.array([row[name] == level for row in rows], dtype=float) for level in levels[1:]]


def fit_cr2(design, outcome, clusters, contrasts, *, inference=True):
    """Fit unweighted OLS using an identity working covariance for CR2."""
    u, singular, vt = np.linalg.svd(design, full_matrices=False)
    tol = np.finfo(float).eps * max(design.shape) * singular[0]
    if sum(singular > tol) != design.shape[1] or len(outcome) <= design.shape[1]:
        raise ValueError("The model design is rank deficient or has no residual degrees of freedom.")
    inverse = np.einsum("ij,kj->ik", vt.T / singular, u)
    coefficients = np.einsum("ij,j->i", inverse, outcome)
    estimates = np.einsum("ij,j->i", contrasts, coefficients)
    if not np.isfinite(estimates).all():
        raise ValueError("The regression produced non-finite coefficient estimates.")
    if not inference:
        return estimates

    projected_outcome = np.einsum("ij,i->j", u, outcome)
    residuals = outcome - np.einsum("ij,j->i", u, projected_outcome)
    country_ids = np.asarray(clusters)
    members = [np.flatnonzero(country_ids == label) for label in sorted(set(clusters))]
    if len(members) < 2:
        raise ValueError("Country clustering requires at least two countries.")
    residual_maker = np.eye(len(outcome)) - np.einsum("ij,kj->ik", u, u)
    contrast_weights = np.einsum("ij,jk->ik", contrasts, inverse)
    scores = []
    projections = []
    for positions in members:
        block = residual_maker[np.ix_(positions, positions)]
        eigenvalues, eigenvectors = np.linalg.eigh(block)
        if eigenvalues.min() < -1e-10:
            raise ValueError("A CR2 residual projection block is not positive semidefinite.")
        keep = eigenvalues > 1e-10
        basis = eigenvectors[:, keep]
        adjustment = np.einsum("ij,kj->ik", basis / np.sqrt(eigenvalues[keep]), basis)
        adjusted = np.einsum("ij,jk->ik", contrast_weights[:, positions], adjustment)
        scores.append(np.einsum("ij,j->i", adjusted, residuals[positions]))
        projections.append(np.einsum("ij,jk->ik", adjusted, residual_maker[positions, :]))

    standard_errors = np.sqrt(np.square(scores).sum(axis=0))
    statistics = []
    for coefficient, error, vectors in zip(estimates, standard_errors, np.asarray(projections).transpose(1, 0, 2)):
        gram = np.einsum("ij,kj->ik", vectors, vectors)
        weights = np.diag(gram)
        contributing = int(np.count_nonzero(weights > np.max(weights) * 1e-10))
        denominator = np.square(gram).sum()
        df = np.trace(gram) ** 2 / denominator if denominator else None
        bound = float(t.ppf(0.975, df)) * error if df and error > 0 else None
        statistics.append({
            "clusters_with_cr2_weight": contributing,
            "estimate": float(coefficient), "cr2_se": float(error) if bound is not None else None,
            "satterthwaite_df": float(df) if bound is not None else None,
            "ci_low": float(coefficient - bound) if bound is not None else None,
            "ci_high": float(coefficient + bound) if bound is not None else None,
        })

    return statistics, {
        "observations": len(outcome), "countries": len(members), "design_rank": design.shape[1],
        "residual_df": len(outcome) - design.shape[1], "condition_number": float(singular[0] / singular[-1]),
        "residual_rmse": float(np.sqrt(np.mean(residuals ** 2))),
    }


@dataclass(frozen=True)
class Model:
    label: str
    outcome: str
    predictor: str
    sample_rule: str = "available"
    extra_required: tuple = ()
    regional: bool = False

    @property
    def level(self):
        return self.outcome == Y_LEVEL

    @property
    def required(self):
        return (self.outcome, self.predictor, *self.extra_required)


def model_design(model, rows):
    year_terms = fixed_columns(rows, "year")
    group_terms = fixed_columns(rows, "iso2") if model.level else []
    values = np.array([row[model.predictor] for row in rows])
    if model.regional:
        masks = [np.array([row["region"] == region for row in rows]) for region in REGIONS]
        slopes = [values * mask for mask in masks]
        if not model.level:
            group_terms = fixed_columns(rows, "region")
        labels = [*REGIONS, "Asia minus Africa", "Latin America minus Africa"]
        contrasts = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [-1, 1, 0], [-1, 0, 1]])
    else:
        slopes = [values]
        labels = ["pooled"]
        contrasts = np.array([[1]])
    nuisance = [np.ones(len(rows)), *year_terms, *group_terms]
    design = np.column_stack([*nuisance, *slopes])
    compare = np.column_stack([np.zeros((len(contrasts), len(nuisance))), contrasts])
    return design, np.array([row[model.outcome] for row in rows]), compare, labels, len(nuisance)


def model_specs(rows):
    for form, outcome, predictor in (("levels", Y_LEVEL, GDP_LEVEL), ("changes", Y_DIFFERENCE, GDP_DIFFERENCE)):
        predictors = (predictor, f"{predictor}_lag1", f"{predictor}_lag2")
        complete_sets = [{(row["iso2"], row["year"]) for row in rows
                          if row[outcome] is not None and row[column] is not None} for column in predictors]
        common = complete_sets[0] == complete_sets[1] == complete_sets[2]
        for lag, column in enumerate(predictors):
            label = f"gdp_{form}_lag{lag}"
            yield Model(label, outcome, column, "available_and_common" if common else "available")
            if not common:
                others = tuple(name for name in predictors if name != column)
                yield Model(f"{label}_common", outcome, column, "common_lags", others)
        yield Model(f"region_{form}_lag0", outcome, predictor, regional=True)

    for form, outcome, gdp, gni in (
        ("levels", Y_LEVEL, GDP_LEVEL, GNI_LEVEL),
        ("changes", Y_DIFFERENCE, GDP_DIFFERENCE, GNI_DIFFERENCE),
    ):
        yield Model(f"real_gni_{form}", outcome, gni, "matched_gni_gdp", (gdp,))
        yield Model(f"matched_gdp_{form}", outcome, gdp, "matched_gni_gdp", (gni,))


def run_models(rows):
    for row in rows:
        gni = row["real_gni_per_capita"]
        growth = row["real_gni_per_capita_growth_pct"]
        row[GNI_LEVEL] = log(gni) if gni is not None and gni > 0 else None
        row[GNI_DIFFERENCE] = log1p(growth / 100) if growth is not None and growth > -100 else None

    estimates, memberships, omitted_country = [], [], []
    for model in model_specs(rows):
        included = []
        for record in rows:
            missing = [column for column in model.required if record[column] is None]
            if not missing:
                included.append(record)
            memberships.append({
                "model": model.label, "iso2": record["iso2"], "year": record["year"],
                "included": not missing, "missing_fields": "|".join(missing),
            })

        design, outcome, contrasts, labels, nuisance_count = model_design(model, included)
        clusters = [r["iso2"] for r in included]
        statistics, diagnostics = fit_cr2(design, outcome, clusters, contrasts)
        nuisance = design[:, :nuisance_count]
        q = np.linalg.qr(nuisance, mode="reduced")[0]
        slopes = design[:, nuisance_count:]
        fitted_slopes = np.einsum("ij,ik->jk", q, slopes)
        net_slopes = slopes - np.einsum("ij,jk->ik", q, fitted_slopes)
        if min(np.square(net_slopes).sum(axis=0)) < 1e-12:
            raise ValueError(f"Insufficient predictor variation for {model.label}.")

        paths = {label: [] for label in labels}
        for country in sorted(set(clusters)):
            subset = [r for r in included if r["iso2"] != country]
            reduced, y, compare, _, _ = model_design(model, subset)
            reduced_estimates = fit_cr2(reduced, y, [r["iso2"] for r in subset], compare, inference=False)
            for term, value in zip(labels, reduced_estimates):
                paths[term].append(float(value))
                omitted_country.append({"model": model.label, "contrast": term, "omitted_country": country,
                                        "estimate": float(value)})

        for term, details in zip(labels, statistics):
            involved = set(REGIONS) if term == "pooled" else set(term.split(" minus "))
            support = {r["iso2"] for r in included if r["region"] in involved}
            estimates.append({
                "model": model.label, "contrast": term, "outcome": model.outcome, "predictor": model.predictor,
                "fixed_effects": "country and year" if model.level else "region and year" if model.regional else "year",
                "sample_rule": model.sample_rule, "omitted_rows": len(rows) - len(included),
                "countries_in_contrast_regions": len(support),
                "minimum_residualized_slope_ss": float(min(np.square(net_slopes).sum(axis=0))),
                **diagnostics, **details,
                "loo_low": min(paths[term]), "loo_high": max(paths[term]),
            })
    return estimates, memberships, omitted_country
