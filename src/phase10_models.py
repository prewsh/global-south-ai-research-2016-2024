"""Sensitivity checks for economic associations, with independent OLS estimates."""

from dataclasses import dataclass
from math import log1p

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.regression.linear_model import OLS

from build_phase6_baseline import STUDY, read_csv
from build_phase8_panel import difference, log_level
from openalex import ROOT
from phase10_benchmarks import observation
from phase9_models import (
    GDP_DIFFERENCE, GDP_LEVEL, GNI_DIFFERENCE, GNI_LEVEL, Y_DIFFERENCE, Y_LEVEL,
    fit_cr2, fixed_columns,
)

PANDEMIC = {2020, 2021}


@dataclass(frozen=True)
class Sensitivity:
    name: str
    outcome: str
    predictor: str
    fixed: str
    scenario: str = "full"
    lag: int = 0
    difference: bool = False
    require: str | None = None


def model_columns(rows, baselines, coverage):
    keys = {(r["iso2"], r["year"]): r for r in [*baselines, *rows]}
    for row in keys.values():
        for kind in ("whole_intensity", "fractional_intensity", "article_intensity", "global_share"):
            row[f"log_{kind}"] = log_level(observation(row, kind))
        audit = coverage.get((row["iso2"], row["year"]), {})
        count = audit.get("stable_2015_top_venue_publications")
        row["log_stable_source_intensity"] = log_level(
            1_000_000 * count / row["population"] if count is not None and row["population"] else None
        )
        row[GNI_LEVEL] = log_level(row["real_gni_per_capita"])
        rate = row["real_gni_per_capita_growth_pct"]
        row[GNI_DIFFERENCE] = log1p(rate / 100) if rate is not None and rate > -100 else None
        for field, label in (("real_gdp_growth", "aggregate_growth"), ("real_gdp_per_capita_growth", "published_growth")):
            rate = row[field]
            row[label] = log1p(rate / 100) if rate is not None and rate > -100 else None
    for r in rows:
        code, year = r["iso2"], r["year"]
        prior, future = keys.get((code, year - 1), {}), keys.get((code, year + 1), {})
        for kind in ("fractional_intensity", "article_intensity", "global_share", "stable_source_intensity"):
            column = f"log_{kind}"
            r[f"delta_{column}"] = difference(r[column], prior.get(column))
        r["lead_gdp_level"] = future.get(GDP_LEVEL)
        r["lead_gdp_difference"] = future.get(GDP_DIFFERENCE)
        r["lag_research_level"] = prior.get(Y_LEVEL)
    return rows


def model_specs():
    for level, outcome, predictor in (("levels", Y_LEVEL, GDP_LEVEL), ("changes", Y_DIFFERENCE, GDP_DIFFERENCE)):
        differences = level == "changes"
        fixed = "year" if differences else "country and year"
        for lag in range(3):
            key = f"{predictor}_lag{lag}" if lag else predictor
            for scenario in ("full", "omit_Indonesia", "omit_Nigeria", "omit_pandemic_outcomes", "omit_pandemic_windows"):
                yield Sensitivity(f"gdp_{level}_lag{lag}_{scenario}", outcome, key, fixed, scenario, lag, differences)
            for label in ("fractional_intensity", "article_intensity", "global_share"):
                alt = f"delta_log_{label}" if differences else f"log_{label}"
                yield Sensitivity(f"{label}_{level}_lag{lag}", alt, key, fixed, lag=lag, difference=differences)
        alt = f"delta_log_stable_source_intensity" if differences else "log_stable_source_intensity"
        yield Sensitivity(f"stable_venue_{level}", alt, predictor, fixed, difference=differences)
        yield Sensitivity(f"gdp_matched_stable_{level}", outcome, predictor, fixed, difference=differences, require=alt)
        gni = GNI_DIFFERENCE if differences else GNI_LEVEL
        yield Sensitivity(f"gni_{level}", outcome, gni, fixed, difference=differences, require=predictor)
        yield Sensitivity(f"gdp_matched_gni_{level}", outcome, predictor, fixed, difference=differences, require=gni)
        for field in ("rd_expenditure_pct_gdp", "researchers_per_million"):
            yield Sensitivity(f"gdp_{level}_observed_{field}", outcome, predictor, fixed,
                              difference=differences, require=field)
        lead = "lead_gdp_difference" if differences else "lead_gdp_level"
        yield Sensitivity(f"gdp_lead_{level}", outcome, lead, fixed, difference=differences)
        yield Sensitivity(f"gdp_matched_lead_{level}", outcome, predictor, fixed, difference=differences, require=lead)

    yield Sensitivity("gdp_levels_pooled_unadjusted", Y_LEVEL, GDP_LEVEL, "pooled")
    yield Sensitivity("gdp_levels_country_only", Y_LEVEL, GDP_LEVEL, "country")
    yield Sensitivity("gdp_levels_country_trends", Y_LEVEL, GDP_LEVEL, "country, year and country trends")
    yield Sensitivity("gdp_changes_published_wdi", Y_DIFFERENCE, "published_growth", "year", difference=True)
    yield Sensitivity("gdp_changes_aggregate", Y_DIFFERENCE, "aggregate_growth", "year", difference=True)
    yield Sensitivity("gdp_levels_on_lagged_research", GDP_LEVEL, "lag_research_level", "country and year")


def passes_scenario(spec, row):
    if spec.scenario == "omit_Indonesia":
        return row["iso2"] != "ID"
    if spec.scenario == "omit_Nigeria":
        return row["iso2"] != "NG"
    year = row["year"]
    if spec.scenario == "omit_pandemic_outcomes":
        return year not in PANDEMIC
    if spec.scenario == "omit_pandemic_windows":
        dates = {year, year - spec.lag}
        if spec.difference:
            dates |= {year - 1, year - spec.lag - 1}
        return dates.isdisjoint(PANDEMIC)
    return True


def fit_design(spec, rows):
    nuisance = [np.ones(len(rows))]
    if "country" in spec.fixed:
        countries = fixed_columns(rows, "iso2")
        nuisance.extend(countries)
    if "year" in spec.fixed:
        nuisance.extend(fixed_columns(rows, "year"))
    if spec.fixed.endswith("country trends"):
        time = np.asarray([r["year"] - STUDY.start for r in rows])
        # Omit one country's trend because year indicators absorb the common linear trend.
        nuisance.extend(dummy * time for dummy in countries)
    x = np.asarray([r[spec.predictor] for r in rows], dtype=float)
    y = np.asarray([r[spec.outcome] for r in rows], dtype=float)
    design = np.column_stack([*nuisance, x])
    contrast = np.zeros((1, design.shape[1]))
    contrast[0, -1] = 1
    groups = [r["iso2"] for r in rows]
    return design, y, contrast, groups


def library_ols(design, outcome, groups):
    # Accelerate can propagate stale floating-point flags through Statsmodels' BLAS calls.
    # Require finite coefficients, intervals and residuals before using any library result.
    with np.errstate(all="ignore"):
        fitted = OLS(outcome, design).fit(
            cov_type="cluster", cov_kwds={"groups": groups, "use_correction": True, "df_correction": True},
            use_t=True,
        )
        interval = fitted.conf_int()[-1]
    if not all(np.isfinite(value).all() for value in (fitted.params, fitted.resid, interval)):
        raise ValueError("Statsmodels returned non-finite comparison values.")
    return fitted, interval


def independent_formula(spec, included, expected):
    """Independently construct the main fixed effects with Patsy rather than numeric dummies."""
    frame = pd.DataFrame({
        "outcome": [r[spec.outcome] for r in included], "predictor": [r[spec.predictor] for r in included],
        "country": [r["iso2"] for r in included], "year": [r["year"] for r in included],
    })
    formula = "outcome ~ predictor + C(year)" + (" + C(country)" if spec.fixed == "country and year" else "")
    with np.errstate(all="ignore"):
        independently_fitted = smf.ols(formula, data=frame).fit()
    value = float(independently_fitted.params["predictor"])
    if not np.isclose(value, expected, rtol=0, atol=1e-8):
        raise ValueError("Independent fixed-effects formula disagrees with the regression design.")
    return value


def run_sensitivity(panel, baseline, coverage):
    model_columns(panel, baseline, coverage)
    phase9 = {r["model"]: r for r in read_csv(ROOT / "data/phase9/model_estimates.csv") if r["contrast"] == "pooled"}
    results, membership, influence = [], [], []
    for spec in model_specs():
        included = []
        for row in panel:
            fields = (spec.outcome, spec.predictor, spec.require)
            missing = [field for field in fields if field and row[field] is None]
            passed = passes_scenario(spec, row)
            if passed and not missing:
                included.append(row)
            membership.append({
                "model": spec.name, "iso2": row["iso2"], "year": row["year"],
                "included": passed and not missing, "excluded_by_scenario": not passed, "missing_fields": "|".join(missing),
            })
        design, outcome, contrast, groups = fit_design(spec, included)
        results_cr2, diagnostics = fit_cr2(design, outcome, groups, contrast)
        cr2 = results_cr2[0]
        fitted, ci = library_ols(design, outcome, groups)
        if not np.isclose(fitted.params[-1], cr2["estimate"], rtol=0, atol=1e-8):
            raise ValueError(f"Statsmodels slope differs for {spec.name}.")
        is_main = spec.name.startswith("gdp_") and spec.name.endswith("_full")
        formula_estimate = None
        if is_main:
            label = spec.name.removesuffix("_full")
            for field in ("estimate", "cr2_se", "ci_low", "ci_high", "satterthwaite_df"):
                if not np.isclose(cr2[field], float(phase9[label][field]), rtol=0, atol=1e-8):
                    raise ValueError(f"Phase 9 results disagree for {label}, {field}.")
            formula_estimate = independent_formula(spec, included, cr2["estimate"])
        if spec.name in {"gdp_levels_lag0_full", "gdp_changes_lag0_full"}:
            with np.errstate(all="ignore"):
                observation_influence = fitted.get_influence()
                leverage = observation_influence.hat_matrix_diag
                cook = observation_influence.cooks_distance[0]
            if not np.isfinite(cook).all() or not np.isfinite(leverage).all():
                raise ValueError("Non-finite observation influence measure.")
            for row, i, j in zip(included, leverage, cook):
                influence.append({
                    "model": spec.name, "iso2": row["iso2"], "country": row["country"], "year": row["year"],
                    "leverage": float(i), "cooks_distance": float(j),
                })
        results.append({
            "model": spec.name, "scenario": spec.scenario, "fixed_effects": spec.fixed,
            "outcome": spec.outcome, "predictor": spec.predictor, "required_additional_measure": spec.require,
            **diagnostics, **cr2, "omitted_rows": len(panel) - len(included),
            "statsmodels_estimate": float(fitted.params[-1]), "independent_formula_estimate": formula_estimate,
            "statsmodels_cr1_se": float(fitted.bse[-1]), "statsmodels_cr1_ci_low": float(ci[0]),
            "statsmodels_cr1_ci_high": float(ci[1]), "statsmodels_cr1_df": len(set(groups)) - 1,
        })
    return results, membership, influence
