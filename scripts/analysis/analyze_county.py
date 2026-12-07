"""Final analysis of the integrated county table (research questions 1-5).

Owner: all (Anishka: income/population; Mahitha: food access, urban/rural, CBP; Elizabeth: maps)
Input : data/integrated/il_county_integrated.csv, data/raw/tiger/il_counties_2024.geojson
Output: results/tables/  correlations.csv, summary_by_group.csv, regression_poisson.csv, key_numbers.json
        results/figures/ map_mcd_per_100k.png, mcd_per_100k_vs_income.png, mcd_per_100k_vs_low_access.png,
                         mcd_per_100k_urban_rural.png, osm_vs_cbp_limited_service.png
Associations only; no causal claims. Usage:  python -m scripts.analysis.analyze_county
"""
import json

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy.stats import spearmanr

from scripts.common import INTEGRATED, RAW, RESULTS

TAB, FIG = RESULTS / "tables", RESULTS / "figures"
df = pd.read_csv(INTEGRATED / "il_county_integrated.csv", dtype={"county_fips": str})
big = df[df["acs_population"] >= 20_000]

# Spearman correlations with bootstrap 95% CIs (2,000 resamples)
tests = [("mcd_per_100k", "median_hh_income", df), ("mcd_per_100k", "acs_population", df),
         ("mcd_count", "acs_population", df), ("mcd_per_100k", "pct_low_access_1_10", df),
         ("mcd_per_100k", "pct_low_access_1_10_upper", df), ("mcd_per_100k", "pct_pop_in_lila_tracts", df),
         ("mcd_per_100k", "pop_density_per_sqmi", df), ("mcd_share_of_limited_service_pct", "median_hh_income", df),
         ("mcd_share_of_limited_service_pct", "pop_density_per_sqmi", df), ("mcd_count", "cbp_limited_service_est", df),
         ("mcd_per_100k", "median_hh_income", big), ("mcd_per_100k", "pct_low_access_1_10", big),
         ("mcd_per_100k", "pct_pop_in_lila_tracts", big)]
rows = []
for y, x, d in tests:
    d = d[[y, x]].dropna().to_numpy()
    rho, p = spearmanr(d[:, 0], d[:, 1])
    rng = np.random.default_rng(477)
    boots = [spearmanr(*d[rng.integers(0, len(d), len(d))].T)[0] for _ in range(2000)]
    lo, hi = np.nanpercentile(boots, [2.5, 97.5])
    rows.append({"outcome": y, "variable": x, "counties": f"{'>=20k' if len(d) == len(big) else 'all'} (n={len(d)})",
                 "spearman_rho": round(rho, 3), "ci95_low": round(lo, 3), "ci95_high": round(hi, 3), "p_value": round(p, 4)})
corr = pd.DataFrame(rows)
corr.to_csv(TAB / "correlations.csv", index=False)

# Urban/rural and income-quartile summaries
summ = pd.concat([df.groupby(col).agg(counties=("county_fips", "size"), restaurants=("mcd_count", "sum"),
                                      population=("acs_population", "sum"), limited_service=("cbp_limited_service_est", "sum"),
                                      counties_with_zero=("mcd_count", lambda s: int((s == 0).sum())),
                                      median_mcd_per_100k=("mcd_per_100k", "median"))
                  .reset_index().rename(columns={col: "group"}).assign(grouping=col)
                  for col in ["urban_rural", "income_quartile"]])
summ["pooled_mcd_per_100k"] = (summ["restaurants"] / summ["population"] * 1e5).round(2)
summ["mcd_share_of_limited_service_pct"] = (summ["restaurants"] / summ["limited_service"] * 100).round(2)
summ = summ[["grouping"] + [c for c in summ if c != "grouping"]]
summ.to_csv(TAB / "summary_by_group.csv", index=False)

# Poisson model: restaurants ~ income + low access + urban, offset log(population), robust SEs; refit without Cook
m = df.assign(log_income=np.log(df["median_hh_income"] / 10_000), la10=df["pct_low_access_1_10"] / 10,
              urban=(df["urban_rural"] == "urban").astype(int), log_pop=np.log(df["acs_population"]))
meaning = {"Intercept": "baseline restaurants per resident (offset = log population)",
           "log_income": "per 1-unit increase in log income (income x 2.72)",
           "la10": "per +10 percentage points of residents with low supermarket access", "urban": "urban vs rural county"}
regs = []
for label, d in [("all 102 counties", m), ("excluding Cook (101)", m[m["county_name"] != "Cook"])]:
    fit = smf.glm("mcd_count ~ log_income + la10 + urban", d, offset=d["log_pop"], family=sm.families.Poisson()).fit(cov_type="HC1")
    ci = np.exp(fit.conf_int())
    regs.append(pd.DataFrame({"model": label, "term": fit.params.index, "coef": fit.params.round(4),
                              "rate_ratio": np.exp(fit.params).round(4), "rr_ci95_low": ci[0].round(4),
                              "rr_ci95_high": ci[1].round(4), "p_value": fit.pvalues.round(4),
                              "pearson_chi2_per_df": round(fit.pearson_chi2 / fit.df_resid, 3),
                              "meaning": fit.params.index.map(meaning)}))
reg = pd.concat(regs, ignore_index=True)
reg.to_csv(TAB / "regression_poisson.csv", index=False)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=150, metadata={"Software": None})
    plt.close(fig)


# Scatter plots against income and low access
for x, label, name in [("median_hh_income", "Median household income (ACS 2020-2024, $)", "mcd_per_100k_vs_income.png"),
                       ("pct_low_access_1_10", "% of population with low supermarket access (USDA 2019)", "mcd_per_100k_vs_low_access.png")]:
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    for grp, color in [("urban", "#2a6f97"), ("rural", "#e09f3e")]:
        d = df[df["urban_rural"] == grp]
        ax.scatter(d[x], d["mcd_per_100k"], s=18 + d["acs_population"] ** 0.5 / 8, alpha=0.7, color=color,
                   label=f"{grp} ({len(d)})", edgecolor="white", linewidth=0.5)
    ax.set(xlabel=label, ylabel="McDonald's per 100,000 residents")
    ax.legend(frameon=False, title="County type (dot size = population)")
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, name)

# Urban vs rural boxplot
fig, ax = plt.subplots(figsize=(5, 4.5))
urb, rur = (df.loc[df["urban_rural"] == g, "mcd_per_100k"] for g in ["urban", "rural"])
ax.boxplot([urb, rur], tick_labels=[f"Urban ({len(urb)})", f"Rural ({len(rur)})"], widths=0.5)
ax.set_ylabel("McDonald's per 100,000 residents")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "mcd_per_100k_urban_rural.png")

# OSM McDonald's vs CBP limited-service restaurants
share = df["mcd_count"].sum() / df["cbp_limited_service_est"].sum()
fig, ax = plt.subplots(figsize=(6, 4.5))
ax.scatter(df["cbp_limited_service_est"] + 1, df["mcd_count"] + 1, s=20, alpha=0.7, color="#2a6f97")
xs = np.logspace(0, np.log10(df["cbp_limited_service_est"].max() + 1), 50)
ax.plot(xs, (xs - 1) * share + 1, color="#e09f3e", label=f"statewide share ({share:.1%})")
ax.set(xscale="log", yscale="log", xlabel="Limited-service restaurant establishments, CBP 2023 (+1, log scale)",
       ylabel="McDonald's in OSM (+1, log scale)")
ax.legend(frameon=False)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "osm_vs_cbp_limited_service.png")

# County maps
geo = gpd.read_file(RAW / "tiger" / "il_counties_2024.geojson")[["GEOID", "geometry"]].to_crs(3528)
geo = geo.merge(df, left_on="GEOID", right_on="county_fips")
fig, axes = plt.subplots(1, 2, figsize=(10, 7))
for ax, col, title, cmap in [(axes[0], "mcd_per_100k", "McDonald's per 100,000 residents", "YlOrRd"),
                             (axes[1], "mcd_share_of_limited_service_pct", "McDonald's as % of limited-service\nrestaurants (CBP 2023)", "PuBu")]:
    geo.plot(column=col, cmap=cmap, legend=True, ax=ax, edgecolor="white", linewidth=0.3,
             missing_kwds={"color": "#dddddd"}, legend_kwds={"shrink": 0.6})
    geo[geo["mcd_count"] == 0].plot(ax=ax, facecolor="none", edgecolor="#333333", hatch="///", linewidth=0.4)
    ax.set_title(title, fontsize=11)
    ax.set_axis_off()
fig.text(0.5, 0.03, "Hatched = no McDonald's in OSM. Grey = no limited-service establishments in CBP. "
         "Sources: OSM contributors (ODbL), ACS 2020-2024, CBP 2023.", ha="center", fontsize=8)
fig.tight_layout(rect=(0, 0.05, 1, 0.94))
fig.savefig(FIG / "map_mcd_per_100k.png", dpi=150, metadata={"Software": None})
plt.close(fig)

# Headline numbers used in README.md
pick = lambda y, x, n="all": corr[(corr.outcome == y) & (corr.variable == x) & corr.counties.str.startswith(n)].iloc[0].to_dict()
key = {"restaurants_in_il": int(df["mcd_count"].sum()), "counties_with_any": int((df["mcd_count"] > 0).sum()),
       "counties_with_zero": df.loc[df["mcd_count"] == 0, "county_name"].tolist(),
       "statewide_per_100k": round(df["mcd_count"].sum() / df["acs_population"].sum() * 1e5, 2),
       "median_county_per_100k": round(df["mcd_per_100k"].median(), 2),
       "top5_by_count": df.nlargest(5, "mcd_count")[["county_name", "mcd_count", "mcd_per_100k"]].to_dict("records"),
       "mcd_share_of_limited_service_pct": round(share * 100, 2),
       "rho_income": pick("mcd_per_100k", "median_hh_income"), "rho_count_population": pick("mcd_count", "acs_population"),
       "rho_rate_population": pick("mcd_per_100k", "acs_population"), "rho_low_access": pick("mcd_per_100k", "pct_low_access_1_10"),
       "rho_lila_big": pick("mcd_per_100k", "pct_pop_in_lila_tracts", ">=20k"),
       "rho_share_income": pick("mcd_share_of_limited_service_pct", "median_hh_income"),
       "rho_share_density": pick("mcd_share_of_limited_service_pct", "pop_density_per_sqmi"),
       "rho_osm_cbp": pick("mcd_count", "cbp_limited_service_est"),
       "poisson": reg.drop(columns="meaning").to_dict("records"), "groups": summ.to_dict("records")}
(TAB / "key_numbers.json").write_text(json.dumps(key, indent=2, default=str))
print(corr.to_string(index=False), reg.to_string(index=False), summ.to_string(index=False), sep="\n\n")
