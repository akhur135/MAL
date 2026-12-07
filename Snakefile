# Snakemake workflow: raw data acquisition -> quality assessment -> cleaning ->
# integration -> post-integration quality -> analysis.
# Run from the repository root:   snakemake --cores 1
# Each rule calls one single-purpose script in scripts/.
#
# Acquisition: raw files are committed (frozen snapshot + SHA-256 in data/raw/manifest.json).
# Each acquire rule runs its script, which downloads the file only if it is missing and
# otherwise verifies its checksum (and stops on a mismatch). The rule's output is the
# script's log in reports/acquisition/, NOT the raw file itself: if the raw files were
# rule outputs, `snakemake --forceall` would delete the committed snapshot before re-running.
# To re-download everything use `bash run_all.sh --refresh` (needs network + Census API key).

PY = "python -m"

rule all:
    input:
        "reports/quality/pre_osm.md",
        "reports/quality/pre_census.md",
        "reports/quality/pre_usda.md",
        "reports/quality/pre_cbp.md",
        "reports/quality/post_integration.md",
        "results/tables/correlations.csv",
        "results/figures/map_mcd_per_100k.png"

# ---------- 1. Acquisition ----------
rule acquire_osm:
    output: "reports/acquisition/acquire_osm.log"
    shell: "{PY} scripts.acquire.acquire_osm > {output}"

rule acquire_census:
    output: "reports/acquisition/acquire_census.log"
    shell: "{PY} scripts.acquire.acquire_census_acs > {output}"

rule acquire_usda:
    output: "reports/acquisition/acquire_usda.log"
    shell: "{PY} scripts.acquire.acquire_usda_fara > {output}"

rule acquire_cbp:
    output: "reports/acquisition/acquire_cbp.log"
    shell: "{PY} scripts.acquire.acquire_cbp > {output}"

rule acquire_tiger:
    output: "reports/acquisition/acquire_tiger.log"
    shell: "{PY} scripts.acquire.acquire_tiger_counties > {output}"

# ---------- 2. Pre-integration quality assessment ----------
rule profile_osm:
    input: rules.acquire_osm.output
    output: "reports/quality/pre_osm.md"
    shell: "{PY} scripts.quality.profile_osm"

rule profile_census:
    input: rules.acquire_census.output
    output: "reports/quality/pre_census.md"
    shell: "{PY} scripts.quality.profile_census"

rule profile_usda:
    input: rules.acquire_usda.output
    output: "reports/quality/pre_usda.md"
    shell: "{PY} scripts.quality.profile_usda"

rule profile_cbp:
    input: rules.acquire_cbp.output
    output: "reports/quality/pre_cbp.md"
    shell: "{PY} scripts.quality.profile_cbp"

# ---------- 3. Cleaning ----------
rule clean_osm:
    input: rules.acquire_osm.output, "reports/quality/pre_osm.md"
    output: "data/processed/osm_mcdonalds_clean.csv"
    shell: "{PY} scripts.clean.clean_osm"

rule clean_census:
    input: rules.acquire_census.output, "reports/quality/pre_census.md"
    output: "data/processed/census_county_clean.csv"
    shell: "{PY} scripts.clean.clean_census"

rule clean_usda:
    input: rules.acquire_usda.output, "reports/quality/pre_usda.md"
    output: "data/processed/usda_county_clean.csv", "data/processed/usda_tract_clean.csv"
    shell: "{PY} scripts.clean.clean_usda"

rule clean_cbp:
    input: rules.acquire_cbp.output, "reports/quality/pre_cbp.md"
    output: "data/processed/cbp_county_clean.csv"
    shell: "{PY} scripts.clean.clean_cbp"

# ---------- 4. Integration ----------
rule assign_counties:
    input: rules.clean_osm.output, rules.acquire_tiger.output
    output: "data/processed/osm_mcdonalds_with_county.csv"
    shell: "{PY} scripts.integrate.assign_counties"

rule integrate:
    input:
        rules.assign_counties.output,
        rules.clean_census.output,
        "data/processed/usda_county_clean.csv",
        rules.clean_cbp.output,
        rules.acquire_tiger.output
    output: "data/integrated/il_county_integrated.csv"
    shell: "{PY} scripts.integrate.integrate_county"

# ---------- 5. Post-integration quality ----------
rule assess_integrated:
    input: rules.integrate.output
    output: "reports/quality/post_integration.md"
    shell: "{PY} scripts.quality.assess_integrated"

# ---------- 6. Analysis ----------
rule analysis:
    input: rules.integrate.output, "reports/quality/post_integration.md", rules.acquire_tiger.output
    output:
        "results/tables/correlations.csv",
        "results/tables/summary_by_group.csv",
        "results/tables/regression_poisson.csv",
        "results/tables/key_numbers.json",
        "results/figures/map_mcd_per_100k.png",
        "results/figures/mcd_per_100k_vs_income.png",
        "results/figures/mcd_per_100k_vs_low_access.png",
        "results/figures/mcd_per_100k_urban_rural.png",
        "results/figures/osm_vs_cbp_limited_service.png"
    shell: "{PY} scripts.analysis.analyze_county"
