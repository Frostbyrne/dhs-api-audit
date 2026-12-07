# DHS STATcompiler API audit: pre-registered checks (written before fetching data)

**Data:** the DHS Program API (https://api.dhsprogram.com/rest/dhs/), all indicators × all surveys × background characteristics. The audit covers the published API values: point estimate, CI, weighted and unweighted denominators, and CharacteristicCategory/Label.

**Classes:**
- **ERROR**: logically impossible.
- **LIKELY ERROR**: a recognisable error signature confirmed by a second signal.
- **ANOMALY**: suspicious but plausibly legitimate. Reported separately; never counted as an error.

All tolerances respect the published precision (1 unit in the last displayed digit).

## A. Record level (ERROR)
- **A1** CI_Low > CI_High, or the value lies outside [CI_Low, CI_High].
- **A2** A "Percent" MeasurementType outside [0, 100]. A rate, count, mean or median below 0.
- **A3** A weighted or unweighted denominator below 0, or an unweighted denominator that isn't an integer.
- **A4** A percentage whose denominator (unweighted) is 0 but whose value is non-null.

## B. Within a survey × indicator (across background characteristics)
- **B1 Denominator additivity (ERROR if > 1% and > 2 cases):** for an exhaustive, mutually exclusive category, the subgroup unweighted Ns must sum to the Total's unweighted N. Examples are Residence (Urban/Rural), Sex, and Wealth quintile (5 groups). A category is treated as exhaustive only if its labels form a known partition (pre-listed in checks/partitions.csv). Missing / "Don't know" rows are included when published.
- **B2 Weighted-mean bound (ERROR):** for proportions and means, the Total lies within [min, max] of the subgroup values of an exhaustive partition (± tolerance). A weighted average must lie between its parts.
- **B3 Weighted-mean identity (LIKELY ERROR):** Total ≈ Σ(weighted N_i × value_i) / Σ weighted N_i for an exhaustive partition. Tolerance: rounding propagation, computed from the display precision.

## C. Across indicators within a survey and characteristic
- **C1 Percent distributions sum to 100 (ERROR if |sum − 100| > n_categories × 0.5 display units + 0.1):** indicator families labelled as a "percent distribution" (DHS IndicatorType "D", or labels with a shared stem whose categories exhaust it), e.g. women by education level, or births by place of delivery.
- **C2 Nesting (ERROR):** a subset is ≤ its superset. Examples: severely stunted ≤ stunted; severely wasted ≤ wasted; modern method ≤ any method; skilled provider ≤ any provider. The pairs are listed explicitly in checks/nesting_pairs.csv.
- **C3 Complement (ERROR):** pairs defined as complements (e.g. "any method" + "not using" = 100) are checked only where DHS labels make the complement explicit.

## D. Across surveys (ANOMALY unless confirmed)
- **D1** A 10ⁿ jump or a sign flip between consecutive surveys of the same country, where the indicator's typical change is small.
- **D2** Identical values across many countries or surveys for a non-trivial indicator (copy signature).

## Guards
- A **live re-check** of every ERROR and LIKELY ERROR flag.
- An **independent hand verification** of a random sample per check, cross-checking the DHS final report tables where available (the PDF URL comes from the API's publications endpoint).
- **Precision published** per check.
- **Known caveats are not errors:** STATcompiler recalculates to standard definitions; MMR comes from the woman's questionnaire only; the 15–49 denominator standard; and Total rows can include "missing" groups. Where a documented reason explains a flag, it is reclassified as ANOMALY with that note.
