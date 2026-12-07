# DHS API Integrity Audit

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24943382.svg)](https://doi.org/10.5281/zenodo.24943382)

**We checked all 20,995,078 values the DHS Program publishes through its STATcompiler API (4,487 indicators × 377 surveys) and found 11 confirmed root causes of error, verified against the surveys' own final reports.**

📊 **Report:** https://frostbyrne.github.io/dhs-api-audit/

## Confirmed root causes (live on 2026-12-07)
1. **Urban/rural rows built from part of the sample**: 49 older surveys. Vietnam 1997 "ever breastfed" shows urban 0.0 / rural 0.0 against a total of 98.6; the report (FR104 Table 9.1) gives 94.3 / 98.3.
2. **Men's response rates of 100% on the wrong base** (SV_RESI): 33 surveys. Maldives 2016 shows 100/100 against a total of 68.5; the report gives 51.1/72.7.
3. **One indicator ID carrying two different indicators**: 1,669 survey×indicator pairs, ≈129k cells (e.g. RH_ANCS_* "of ANC" vs "of all").
4. **Ever-married samples not adjusted to all women** in some subgroup rows (PK1991, NP2001).
5. **Sub-population numerators divided by everyone** (KE2014 smoking in the home: 40.5 vs 85.0 in the report).
6. **"Knowledge of a method" above 100%**, from components summed instead of combined (PH2008 110.3 = sum of components).
7. **Single-survey construction errors** (DR1996 ORT, IA1993 ANC distribution totalling about 148%, ET2000 education).
8. **Denominators from the wrong base** (cooking place: population instead of households; girls' FGM).
9. **Misaligned unweighted Ns** in violence indicators (648 cells, 132 surveys).
10. **"Any method" recalculated while "not using" was not** (sum under 100, 7 surveys).
11. **Impossible derived statistics** (negative relative errors, a −8 minute interview).

## Method
- **Snapshot:** `fetch/`. Row counts equal the API's RecordCount for every request.
- **Pre-registered checks:** [CHECKS.md](CHECKS.md), implemented in `checks/` with unit tests.
- **Live re-check:** 370/370 sampled cells unchanged.
- **Independent verification:** a seeded random sample of 393 flags with **30 final-report table comparisons** ([verify/CONFIRMED.md](verify/CONFIRMED.md), [verify/precision.csv](verify/precision.csv)).
- **Precision:** several checks had low precision because documented DHS conventions dominate them. These families are named explicitly in the report and are not counted as errors.

## Limitations
- We audit the API that STATcompiler is built on; the final reports remain the authoritative tables.
- Root-cause extents are counted with rules derived from the hand checks; about 540 flags are unresolved.
- The DHS user forum blocks automated reading, so a manual search for prior reports is advisable.

Code is MIT; outputs are CC-BY-4.0. DHS data is © ICF / The DHS Program. This is an independent audit, not affiliated with ICF, USAID or the DHS Program. The snapshot parquet is attached to the release.
