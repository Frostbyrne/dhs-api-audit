# Top examples per check

Up to 5 clearest flags per check (largest violation relative to tolerance, one per survey x indicator; flags whose final class is ANOMALY because of a documented caveat are listed only if no unexplained flag exists). API links: `breakdown=background` gives subgroup rows; the Total row (IsTotal=1) is in `breakdown=national`. STATcompiler (https://www.statcompiler.com/en/) has no stable deep-link format; select the survey and indicator named.


## Method notes and deviations from CHECKS.md (all labelled post-hoc)

- **class vs class_final.** `class` is the pre-registered class. `class_final` differs only where
  `posthoc_note` starts with `CAVEAT:` and names the CHECKS.md convention applied (missing group in the
  Total, 15-49 standard, MMR from the woman's questionnaire). Other notes explain without reclassifying.
- **C1 families (post-hoc operationalisation).** In this API IndicatorType `D` means *Denominator*, not
  distribution, so the pre-registered rule cannot be used literally. A family = indicators (type I or S,
  Percent) whose `IndicatorTotalId` points to a type-`T` 'Total' (=100%) indicator, split by `Level2`.
  Subtotal members ('Any ...', 'Total') are dropped by label. Then members are dropped greedily until at least 80%
  of survey x characteristic groups sum to 100 within tolerance; families that never get there are not used.
  See checks/distribution_families.csv.
- **B comparator.** Where the API publishes a `Total 15-49` row (men 15-59, some 15-64 samples), the
  background subgroups refer to 15-49, so that row is the comparator (15-49 standard caveat). Evidence says which.
- **B 'missing' caveat.** Applied only to partitions that can have a missing category (education), and only
  for shortfalls of at most 5% of the Total N. Residence, sex, wealth, marital status and children ever born
  cannot have unpublished groups, so a shortfall there is not explained.
- **A1x, B1w, X1, X2 are post-hoc checks** (`posthoc_check=True`). A1x: the CILow/CIHigh fields are
  empty in the API, so CI-bound indicators (type C) are paired with their base indicator. B1w: weighted-N
  additivity. X1: one cell published under >1 DataId. X2: one IndicatorId shared by catalogue entries with
  different labels. Survey x indicator pairs with conflicting X1 duplicates are excluded from the other checks.
- **D1 details:** consecutive surveys of a country by SurveyYear; jump = ratio within 0.1 log10 of 10^n
  (n>=1); the indicator's median |log10 change| <= 0.15; materiality guard (the larger value >= 10 display
  units, and >= 1.0 for percents); counts excluded. **D2:** an identical full non-Region background vector
  (>=10 rows, >=5 distinct non-0/100 values) in two surveys, or an identical Total (value, Nw, Nu>=50).
- **A2 post-hoc conventions.** Mean z-scores (negative by definition) and gross attendance ratios
  (can exceed 100) were caught by the pre-registered wording. They are set to ANOMALY with a `POST-HOC
  CONVENTION:` note.
- **B post-hoc conventions.** (a) For age partitions, if a contiguous run of age groups sums exactly to
  the Total N, the Total covers that narrower range (e.g. 'married by 15' among women 20-49). Data-verified,
  `POST-HOC CONVENTION:`. (b) For men's/women's indicators in surveys whose eligible ages go past 49, a subgroup
  shortfall counts as the 15-49 caveat. (c) The 'missing' threshold is 5% of the Total N (25% for
  child-level indicators, where the mother's education is missing for non-interviewed mothers).
  The thresholds are post-hoc.
- **C1 annotations.** Under-sums of at most 2 points in surveys that publish no 'missing/don't know' member of
  the distribution get the missing-group caveat (threshold post-hoc). Under-sums in subgroups lacking members that
  the survey publishes elsewhere are put down to DHS small-cell suppression (`POST-HOC CONVENTION`). Over-sums are
  never explained.
- **B2/B3 scope (post-hoc clarification).** Only IndicatorType 'I' Percent/Mean indicators. Excluded: standard
  errors, relative errors and CI bounds (types E and C, labelled 'Percent' but not means), and composition
  indicators whose subgroup values are population shares (Total = 100 and the parts sum to 100).
- **C1 scope.** A survey x characteristic group is tested for under-sums only if the survey publishes the
  family's full member set. Over-sums are always tested.
- **Ids.** `ids` lists API DataIds; a NEGATIVE id is a `breakdown=national` (Total) row: DataIds are not
  unique across breakdowns (national and background use separate sequences; 831k national DataIds
  collide with background DataIds).
- **Live re-check** covers a random sample of flagged (indicator, survey) pairs (see flags_summary.csv
  columns). The hand verification against DHS final-report PDFs has NOT been done yet.


## A2  (40042 flags; 210 not explained by a caveat)

- **MA2003DHS** / `CM_ECMR_C_PNX` (Postneonatal mortality - relative error) / Education: Higher
  - value=-99.519 (Rate) -- negative Rate
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CM_ECMR_C_PNX&surveyIds=MA2003DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CM_ECMR_C_PNX&surveyIds=MA2003DHS&breakdown=national&f=html)
- **MW2024DHS** / `DV_PPSV_W_UNW` (Number of women who have experienced sexual violence (unweighted)) / Total: Total
  - value=2815 (Percent) -- percent outside [0,100]
  - class=ERROR final=ERROR; live re-check: confirmed; note: catalogue MeasurementType is 'Percent' but the label is a count: metadata error, not a value error
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=DV_PPSV_W_UNW&surveyIds=MW2024DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=DV_PPSV_W_UNW&surveyIds=MW2024DHS&breakdown=national&f=html)
- **IA1993DHS** / `RH_ANCP_W_TOT` (Antenatal care: Total) / Region: Rajasthan
  - value=174.3 (Percent) -- percent outside [0,100]
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=RH_ANCP_W_TOT&surveyIds=IA1993DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=RH_ANCP_W_TOT&surveyIds=IA1993DHS&breakdown=national&f=html)
- **BF2021DHS** / `FP_KMTM_W_INJ` (Knowledge of injections (married women)) / Total: Total
  - value=159.1 (Percent) -- percent outside [0,100]
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_KMTM_W_INJ&surveyIds=BF2021DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_KMTM_W_INJ&surveyIds=BF2021DHS&breakdown=national&f=html)
- **BF2021DHS** / `FP_KMTU_W_INJ` (Knowledge of injections (sexually active unmarried women)) / Total: Total
  - value=157.5 (Percent) -- percent outside [0,100]
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_KMTU_W_INJ&surveyIds=BF2021DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_KMTU_W_INJ&surveyIds=BF2021DHS&breakdown=national&f=html)

## B1  (20096 flags; 7355 not explained by a caveat)

- **TR2008DHS** / `FE_TNPG_W_CBR` (Teenagers who have begun childbearing) / Education
  - sum(Nu_i)=6290 Total Nu=2267 -- partition edu4 vs Total: diff=4023 (+177.5%)
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns EXCEED the Total N by 177.5%
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_TNPG_W_CBR&surveyIds=TR2008DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_TNPG_W_CBR&surveyIds=TR2008DHS&breakdown=national&f=html)
- **TZ1992DHS** / `CN_NUTS_C_HA2` (Children stunted) / Residence
  - sum(Nu_i)=297 Total Nu=6157 -- partition residence vs Total: diff=-5860 (-95.2%)
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns cover only 4.8% of the Total N, but this partition cannot have unpublished groups; no documented convention applies
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_NUTS_C_HA2&surveyIds=TZ1992DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_NUTS_C_HA2&surveyIds=TZ1992DHS&breakdown=national&f=html)
- **TZ1992DHS** / `CN_BRFI_C_EVR` (Children ever breastfed) / Residence
  - sum(Nu_i)=179 Total Nu=3363 -- partition residence vs Total: diff=-3184 (-94.7%)
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns cover only 5.3% of the Total N, but this partition cannot have unpublished groups; no documented convention applies
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_BRFI_C_EVR&surveyIds=TZ1992DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_BRFI_C_EVR&surveyIds=TZ1992DHS&breakdown=national&f=html)
- **TZ1992DHS** / `AN_NUTS_W_NM1` (Number of women) / Residence
  - sum(Nu_i)=280 Total Nu=5229 -- partition residence vs Total: diff=-4949 (-94.6%)
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns cover only 5.4% of the Total N, but this partition cannot have unpublished groups; no documented convention applies
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=AN_NUTS_W_NM1&surveyIds=TZ1992DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=AN_NUTS_W_NM1&surveyIds=TZ1992DHS&breakdown=national&f=html)
- **PK2006DHS** / `HC_RMSL_H_1RM` (Households with one room for sleeping) / Wealth quintile
  - sum(Nu_i)=13841 Total Nu=95423 -- partition wealth5 vs Total: diff=-81582 (-85.5%)
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns cover only 14.5% of the Total N, but this partition cannot have unpublished groups; no documented convention applies
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_RMSL_H_1RM&surveyIds=PK2006DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_RMSL_H_1RM&surveyIds=PK2006DHS&breakdown=national&f=html)

## B1w  (18100 flags; 8405 not explained by a caveat)

- **NI2006DHS** / `CH_KORS_W_UNW` (Number of women with a live birth in the last five years (unweighted)) / Education
  - sum(Nw_i)=37 Total Nw=1 -- partition edu4 vs Total: diff=36 (+3600.0%)
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns EXCEED the Total N by 3600.0%
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_KORS_W_UNW&surveyIds=NI2006DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_KORS_W_UNW&surveyIds=NI2006DHS&breakdown=national&f=html)
- **AM2000DHS** / `HA_AFSY_W_UN2` (Number of young women age 18-24 (unweighted)) / Education
  - sum(Nw_i)=39 Total Nw=2 -- partition edu4 vs Total: diff=37 (+1850.0%)
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns EXCEED the Total N by 1850.0%
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HA_AFSY_W_UN2&surveyIds=AM2000DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HA_AFSY_W_UN2&surveyIds=AM2000DHS&breakdown=national&f=html)
- **ZW2005DHS** / `HA_MINJ_W_UN1` (Number of women receiving medical injections in the past 12 months (unweighted)) / Age (5-year groups)
  - sum(Nw_i)=49 Total Nw=6 -- partition age5_1549 vs Total: diff=43 (+716.7%)
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns EXCEED the Total N by 716.7%
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HA_MINJ_W_UN1&surveyIds=ZW2005DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HA_MINJ_W_UN1&surveyIds=ZW2005DHS&breakdown=national&f=html)
- **AO2023DHS** / `HC_LTFL_H_UNW` (Number of households (unweighted)) / Wealth quintile
  - sum(Nw_i)=7 Total Nw=1 -- partition wealth5 vs Total: diff=6 (+600.0%)
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns EXCEED the Total N by 600.0%
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_LTFL_H_UNW&surveyIds=AO2023DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_LTFL_H_UNW&surveyIds=AO2023DHS&breakdown=national&f=html)
- **TR2008DHS** / `FE_TNPG_W_CBR` (Teenagers who have begun childbearing) / Education (2 groups)
  - sum(Nw_i)=5517 Total Nw=1871 -- partition edu2 vs Total: diff=3646 (+194.9%)
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns EXCEED the Total N by 194.9%
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_TNPG_W_CBR&surveyIds=TR2008DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_TNPG_W_CBR&surveyIds=TR2008DHS&breakdown=national&f=html)

## B2  (527 flags; 247 not explained by a caveat)

- **VN1997DHS** / `CN_BRFI_C_EVR` (Children ever breastfed) / Residence
  - Total=98.6 subgroup range=[0,0] -- partition residence vs Total: Total outside subgroup range by 98.6
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_BRFI_C_EVR&surveyIds=VN1997DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_BRFI_C_EVR&surveyIds=VN1997DHS&breakdown=national&f=html)
- **LK1987DHS** / `FE_TNPG_W_CBR` (Teenagers who have begun childbearing) / Education (2 groups)
  - Total=5 subgroup range=[70.3,73.8] -- partition edu2 vs Total: Total outside subgroup range by 65.3
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup N shortfall 93.2% is too large for a 'missing' group; not reclassified
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_TNPG_W_CBR&surveyIds=LK1987DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_TNPG_W_CBR&surveyIds=LK1987DHS&breakdown=national&f=html)
- **MV2016DHS** / `SV_RESI_M_INT` (Sample implementation: Eligible men completed) / Residence
  - Total=68.5 subgroup range=[100,100] -- partition residence vs Total: Total outside subgroup range by 31.5
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns cover only 68.5% of the Total N, but this partition cannot have unpublished groups; no documented convention applies
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SV_RESI_M_INT&surveyIds=MV2016DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SV_RESI_M_INT&surveyIds=MV2016DHS&breakdown=national&f=html)
- **TZ1992DHS** / `CN_NUTS_C_WH2` (Children wasted) / Residence
  - Total=7.1 subgroup range=[13.7,15.9] -- partition residence vs Total: Total outside subgroup range by 6.6
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns cover only 4.8% of the Total N, but this partition cannot have unpublished groups; no documented convention applies
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_NUTS_C_WH2&surveyIds=TZ1992DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_NUTS_C_WH2&surveyIds=TZ1992DHS&breakdown=national&f=html)
- **TZ1996DHS** / `AN_NUTS_W_NRM` (Women with normal BMI (18.5-24.9)) / Residence
  - Total=77.5 subgroup range=[71.3,71.6] -- partition residence vs Total: Total outside subgroup range by 5.9
  - class=ERROR final=ERROR; live re-check: confirmed; note: subgroup Ns cover only 7.8% of the Total N, but this partition cannot have unpublished groups; no documented convention applies
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=AN_NUTS_W_NRM&surveyIds=TZ1996DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=AN_NUTS_W_NRM&surveyIds=TZ1996DHS&breakdown=national&f=html)

## B3  (6945 flags; 1950 not explained by a caveat)

- **VN1997DHS** / `CN_BRFI_C_EVR` (Children ever breastfed) / Residence
  - Total=98.6 weighted mean of parts=0.000 -- partition residence vs Total: |diff|=98.600 > tol 0.100; sumNw=1140 TotNw=1140
  - class=LIKELY ERROR final=LIKELY ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_BRFI_C_EVR&surveyIds=VN1997DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_BRFI_C_EVR&surveyIds=VN1997DHS&breakdown=national&f=html)
- **LK1987DHS** / `FE_TNPG_W_CBR` (Teenagers who have begun childbearing) / Education (2 groups)
  - Total=5 weighted mean of parts=72.405 -- partition edu2 vs Total: |diff|=67.405 > tol 0.113; sumNw=133 TotNw=1949
  - class=LIKELY ERROR final=LIKELY ERROR; live re-check: confirmed; note: subgroup N shortfall 93.2% is too large for a 'missing' group; not reclassified
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_TNPG_W_CBR&surveyIds=LK1987DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_TNPG_W_CBR&surveyIds=LK1987DHS&breakdown=national&f=html)
- **MV2016DHS** / `SV_RESI_M_INT` (Sample implementation: Eligible men completed) / Residence
  - Total=68.5 weighted mean of parts=100.000 -- partition residence vs Total: |diff|=31.500 > tol 0.100; sumNw=4342 TotNw=6335
  - class=LIKELY ERROR final=LIKELY ERROR; live re-check: confirmed; note: subgroup Ns cover only 68.5% of the Total N, but this partition cannot have unpublished groups; no documented convention applies
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SV_RESI_M_INT&surveyIds=MV2016DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SV_RESI_M_INT&surveyIds=MV2016DHS&breakdown=national&f=html)
- **RW1992DHS** / `CN_NUTS_C_HA3` (Children severely stunted) / Residence
  - Total=27.2 weighted mean of parts=42.163 -- partition residence vs Total: |diff|=14.963 > tol 0.121; sumNw=722 TotNw=4395
  - class=LIKELY ERROR final=LIKELY ERROR; live re-check: confirmed; note: subgroup Ns cover only 20.9% of the Total N, but this partition cannot have unpublished groups; no documented convention applies
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_NUTS_C_HA3&surveyIds=RW1992DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_NUTS_C_HA3&surveyIds=RW1992DHS&breakdown=national&f=html)
- **EG1995DHS** / `AN_NUTS_W_OWT` (Women who are overweight or obese according to BMI (>=25.0)) / Residence
  - Total=51.9 weighted mean of parts=64.038 -- partition residence vs Total: |diff|=12.138 > tol 0.113; sumNw=1333 TotNw=6315
  - class=LIKELY ERROR final=LIKELY ERROR; live re-check: confirmed; note: subgroup Ns cover only 23.8% of the Total N, but this partition cannot have unpublished groups; no documented convention applies
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=AN_NUTS_W_OWT&surveyIds=EG1995DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=AN_NUTS_W_OWT&surveyIds=EG1995DHS&breakdown=national&f=html)

## C1  (12446 flags; 1178 not explained by a caveat)

- **ZW2005DHS** / `EM_MERN_W_TOT|Control over husband's cash earnings` (Women whose husband/partner decides how her husband's earnings are used; Women who decide jointly with partner how her husband's earnings are used; Women for whom 'other' decides how her husband's earnings are used) / Woman's earning relative to husband's earnings: Woman worked but has no cash earnings
  - sum=0.00 over 4 members -- |sum-100|=100.00 > tol 0.30
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=EM_MERN_W_HUS,EM_MERN_W_JNT,EM_MERN_W_OTH,EM_MERN_W_WIF&surveyIds=ZW2005DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=EM_MERN_W_HUS,EM_MERN_W_JNT,EM_MERN_W_OTH,EM_MERN_W_WIF&surveyIds=ZW2005DHS&breakdown=national&f=html)
- **CD2023DHS** / `FI_OCFI_W_TOT|Fistula treatment outcome` (Women with fistula-like symptoms whose treatment did not reduce leakage at all; Women with fistula-like symptoms whose treatment reduced but did not stop leakage; Women with fistula-like symptoms whose treatment stopped leakage completely) / Total: Total
  - sum=33.50 over 3 members -- |sum-100|=66.50 > tol 0.25
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FI_OCFI_W_LNR,FI_OCFI_W_LRS,FI_OCFI_W_LSC&surveyIds=CD2023DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FI_OCFI_W_LNR,FI_OCFI_W_LRS,FI_OCFI_W_LSC&surveyIds=CD2023DHS&breakdown=national&f=html)
- **PE2012DHS** / `HC_LVAR_C_TOT|Children's living arrangements and orphanhood` (Children living with both parents; Children living with father, mother alive; Children living with father, mother dead) / Age: 15-17
  - sum=0.00 over 10 members -- |sum-100|=100.00 > tol 0.60
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_LVAR_C_BTH,HC_LVAR_C_FMA,HC_LVAR_C_FMD,HC_LVAR_C_MFA,HC_LVAR_C_MFD,HC_LVAR_C_NBA,HC_LVAR_C_NBD,HC_LVAR_C_NFA,HC_LVAR_C_NMA,HC_LVAR_C_NMS&surveyIds=PE2012DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_LVAR_C_BTH,HC_LVAR_C_FMA,HC_LVAR_C_FMD,HC_LVAR_C_MFA,HC_LVAR_C_MFD,HC_LVAR_C_NBA,HC_LVAR_C_NBD,HC_LVAR_C_NFA,HC_LVAR_C_NMA,HC_LVAR_C_NMS&surveyIds=PE2012DHS&breakdown=national&f=html)
- **KE2014DHS** / `HC_CHAR_P_TOT|Frequency of smoking in the home` (Population with smoking in the household daily; Population with smoking in the household less than monthly; Population with smoking in the household monthly) / Region: Coast
  - sum=46.30 over 5 members -- |sum-100|=53.70 > tol 0.35
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_SMKH_P_DLY,HC_SMKH_P_LES,HC_SMKH_P_MLY,HC_SMKH_P_NEV,HC_SMKH_P_WLY&surveyIds=KE2014DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_SMKH_P_DLY,HC_SMKH_P_LES,HC_SMKH_P_MLY,HC_SMKH_P_NEV,HC_SMKH_P_WLY&surveyIds=KE2014DHS&breakdown=national&f=html)
- **AO2015DHS** / `EM_EMPT_W_TTO|Type of employment` (Women who worked all year; Women who worked occasionally; Women who worked seasonally) / Type of employment (agricultural/non-agricultural): Non-agricultural work
  - sum=61.80 over 3 members -- |sum-100|=38.20 > tol 0.25
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=EM_EMPT_W_AYR,EM_EMPT_W_OCC,EM_EMPT_W_SES&surveyIds=AO2015DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=EM_EMPT_W_AYR,EM_EMPT_W_OCC,EM_EMPT_W_SES&surveyIds=AO2015DHS&breakdown=national&f=html)

## C2  (40 flags; 40 not explained by a caveat)

- **DR1996DHS** / `CH_DIAT_C_INC <= CH_DIAT_C_ORI` (Treatment of diarrhea: Increased fluids; Treatment of diarrhea: ORT or increased fluids) / Region: Region I
  - subset=18.2 superset=6.8 -- increased fluids is a subset of ORT-or-increased-fluids
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_DIAT_C_INC,CH_DIAT_C_ORI&surveyIds=DR1996DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_DIAT_C_INC,CH_DIAT_C_ORI&surveyIds=DR1996DHS&breakdown=national&f=html)
- **DR1996DHS** / `CH_DIAT_C_INC <= CH_DIAT_C_ORI` (Treatment of diarrhea: Increased fluids; Treatment of diarrhea: ORT or increased fluids) / Region: Region I
  - subset=16.4 superset=5.5 -- increased fluids is a subset of ORT-or-increased-fluids
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_DIAT_C_INC,CH_DIAT_C_ORI&surveyIds=DR1996DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_DIAT_C_INC,CH_DIAT_C_ORI&surveyIds=DR1996DHS&breakdown=national&f=html)

## C3  (43 flags; 43 not explained by a caveat)

- **JO2007DHS** / `FP_CUSM_W_ANY + FP_CUSM_W_NCU` (Married women currently using any method of contraception; Married women not currently using any method) / Age (5-year groups): 40-44
  - 65.7 + 33.4 = 99.1 -- any method + "not currently using any method" = 100 (married women)
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSM_W_ANY,FP_CUSM_W_NCU&surveyIds=JO2007DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSM_W_ANY,FP_CUSM_W_NCU&surveyIds=JO2007DHS&breakdown=national&f=html)
- **NG1990DHS** / `FP_CUSU_W_ANY + FP_CUSU_W_NCU` (Current use of any method of contraception (sexually active unmarried women); Sexually active unmarried women not currently using any method) / Education: Primary
  - 27.8 + 71.8 = 99.6 -- any method + "not currently using any method" = 100 (sexually active unmarried women)
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSU_W_ANY,FP_CUSU_W_NCU&surveyIds=NG1990DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSU_W_ANY,FP_CUSU_W_NCU&surveyIds=NG1990DHS&breakdown=national&f=html)
- **HN2011DHS** / `FP_CUSA_W_ANY + FP_CUSA_W_NCU` (Current use of any method of contraception (all women); Women not currently using any method) / Region: El Paraíso
  - 51.8 + 47.9 = 99.7 -- any method + "not currently using any method" = 100 (all women)
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSA_W_ANY,FP_CUSA_W_NCU&surveyIds=HN2011DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSA_W_ANY,FP_CUSA_W_NCU&surveyIds=HN2011DHS&breakdown=national&f=html)
- **JO2007DHS** / `FP_CUSM_W_ANY + FP_CUSM_W_NCU` (Married women currently using any method of contraception; Married women not currently using any method) / Age (10-year groups): 40-49
  - 60.7 + 38.7 = 99.4 -- any method + "not currently using any method" = 100 (married women)
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSM_W_ANY,FP_CUSM_W_NCU&surveyIds=JO2007DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSM_W_ANY,FP_CUSM_W_NCU&surveyIds=JO2007DHS&breakdown=national&f=html)
- **MA1987DHS** / `FP_CUSM_W_ANY + FP_CUSM_W_NCU` (Married women currently using any method of contraception; Married women not currently using any method) / Education: Primary
  - 56.8 + 42.6 = 99.4 -- any method + "not currently using any method" = 100 (married women)
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSM_W_ANY,FP_CUSM_W_NCU&surveyIds=MA1987DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSM_W_ANY,FP_CUSM_W_NCU&surveyIds=MA1987DHS&breakdown=national&f=html)

## D1  (503 flags; 0 not explained by a caveat)

- **ML2006DHS -> ML2012DHS** / `DV_AFSV_W_A10` (Sexual violence before exact age 10) / Total
  - 100 -> 0.1 -- ratio ~ 10^-3; indicator median |log10 change|=0.097
  - class=ANOMALY final=ANOMALY; note: note: STATcompiler recalculates to standard definitions; a definitional change between surveys can move values
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=DV_AFSV_W_A10&surveyIds=ML2006DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=DV_AFSV_W_A10&surveyIds=ML2006DHS&breakdown=national&f=html)
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=DV_AFSV_W_A10&surveyIds=ML2012DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=DV_AFSV_W_A10&surveyIds=ML2012DHS&breakdown=national&f=html)
- **GY2005AIS -> GY2009DHS** / `MA_CWIV_W_2PW` (Number of co-wives: Two or more wives) / Total
  - 99.6 -> 0.1 -- ratio ~ 10^-3; indicator median |log10 change|=0.116
  - class=ANOMALY final=ANOMALY; note: note: STATcompiler recalculates to standard definitions; a definitional change between surveys can move values
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=MA_CWIV_W_2PW&surveyIds=GY2005AIS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=MA_CWIV_W_2PW&surveyIds=GY2005AIS&breakdown=national&f=html)
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=MA_CWIV_W_2PW&surveyIds=GY2009DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=MA_CWIV_W_2PW&surveyIds=GY2009DHS&breakdown=national&f=html)
- **ID2012DHS -> ID2017DHS** / `CH_ARSA_C_GHC` (Of children with symptoms of ARI for whom advice or treatment was sought, children receiving from a government health center) / Total
  - 25.1 -> 0.2 -- ratio ~ 10^-2; indicator median |log10 change|=0.143
  - class=ANOMALY final=ANOMALY; note: note: STATcompiler recalculates to standard definitions; a definitional change between surveys can move values
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_ARSA_C_GHC&surveyIds=ID2012DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_ARSA_C_GHC&surveyIds=ID2012DHS&breakdown=national&f=html)
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_ARSA_C_GHC&surveyIds=ID2017DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_ARSA_C_GHC&surveyIds=ID2017DHS&breakdown=national&f=html)
- **NI2006DHS -> NI2012DHS** / `ML_IPTP_W_SPF` (SP/Fansidar use during pregnancy) / Total
  - 0.5 -> 62.7 -- ratio ~ 10^+2; indicator median |log10 change|=0.070
  - class=ANOMALY final=ANOMALY; note: note: STATcompiler recalculates to standard definitions; a definitional change between surveys can move values
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=ML_IPTP_W_SPF&surveyIds=NI2006DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=ML_IPTP_W_SPF&surveyIds=NI2006DHS&breakdown=national&f=html)
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=ML_IPTP_W_SPF&surveyIds=NI2012DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=ML_IPTP_W_SPF&surveyIds=NI2012DHS&breakdown=national&f=html)
- **TD1997DHS -> TD2004DHS** / `EM_OCCP_W_SAL` (Women's occupation: Sales, services) / Total
  - 50.1 -> 0.4 -- ratio ~ 10^-2; indicator median |log10 change|=0.104
  - class=ANOMALY final=ANOMALY; note: note: STATcompiler recalculates to standard definitions; a definitional change between surveys can move values
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=EM_OCCP_W_SAL&surveyIds=TD1997DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=EM_OCCP_W_SAL&surveyIds=TD1997DHS&breakdown=national&f=html)
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=EM_OCCP_W_SAL&surveyIds=TD2004DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=EM_OCCP_W_SAL&surveyIds=TD2004DHS&breakdown=national&f=html)

## D2  (20 flags; 0 not explained by a caveat)

- **KE1993DHS = KE2020MIS** / `SV_HRES_H_REF` (Sample implementation: Households refused) / Total
  - value=0.8 Nw=8185 Nu=8185 -- identical Total value and both denominators in 2 surveys
  - class=ANOMALY final=ANOMALY; note: POST-HOC context: only 13% of the 387 shared Totals are identical; same sample size + coincident value is likely
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SV_HRES_H_REF&surveyIds=KE1993DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SV_HRES_H_REF&surveyIds=KE1993DHS&breakdown=national&f=html)
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SV_HRES_H_REF&surveyIds=KE2020MIS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SV_HRES_H_REF&surveyIds=KE2020MIS&breakdown=national&f=html)
- **DR1996DHS = GA2012DHS** / `FE_CEBA_W_MND` (Mean number of children died) / Total
  - value=0.17 Nw=8422 Nu=8422 -- identical Total value and both denominators in 2 surveys
  - class=ANOMALY final=ANOMALY; note: POST-HOC context: only 9% of the 1898 shared Totals are identical; same sample size + coincident value is likely
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_CEBA_W_MND&surveyIds=DR1996DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_CEBA_W_MND&surveyIds=DR1996DHS&breakdown=national&f=html)
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_CEBA_W_MND&surveyIds=GA2012DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FE_CEBA_W_MND&surveyIds=GA2012DHS&breakdown=national&f=html)
- **DR1996DHS = GA2012DHS** / `FP_CUSA_W_OTR` (Current use of other traditional methods (all women)) / Total
  - value=0.3 Nw=8422 Nu=8422 -- identical Total value and both denominators in 2 surveys
  - class=ANOMALY final=ANOMALY; note: POST-HOC context: only 9% of the 1898 shared Totals are identical; same sample size + coincident value is likely
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSA_W_OTR&surveyIds=DR1996DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSA_W_OTR&surveyIds=DR1996DHS&breakdown=national&f=html)
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSA_W_OTR&surveyIds=GA2012DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_CUSA_W_OTR&surveyIds=GA2012DHS&breakdown=national&f=html)
- **DR1996DHS = GA2012DHS** / `FP_NADA_W_TDT` (Total demand for family planning, total (all women)) / Total
  - value=54.4 Nw=8422 Nu=8422 -- identical Total value and both denominators in 2 surveys
  - class=ANOMALY final=ANOMALY; note: POST-HOC context: only 9% of the 1898 shared Totals are identical; same sample size + coincident value is likely
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_NADA_W_TDT&surveyIds=DR1996DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_NADA_W_TDT&surveyIds=DR1996DHS&breakdown=national&f=html)
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_NADA_W_TDT&surveyIds=GA2012DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=FP_NADA_W_TDT&surveyIds=GA2012DHS&breakdown=national&f=html)
- **MD1997DHS = ZM1992DHS** / `SX_LSEX_W_NSX` (Recent sexual activity: Never had sex) / Total
  - value=12.1 Nw=7060 Nu=7060 -- identical Total value and both denominators in 2 surveys
  - class=ANOMALY final=ANOMALY; note: POST-HOC context: only 9% of the 1523 shared Totals are identical; same sample size + coincident value is likely
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SX_LSEX_W_NSX&surveyIds=MD1997DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SX_LSEX_W_NSX&surveyIds=MD1997DHS&breakdown=national&f=html)
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SX_LSEX_W_NSX&surveyIds=ZM1992DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=SX_LSEX_W_NSX&surveyIds=ZM1992DHS&breakdown=national&f=html)

## X1  (11383 flags; 1669 not explained by a caveat)

- **CO2010DHS** / `RH_ANCS_W_BLP` (Antenatal care content (of all): Blood pressure measured) / Total: Total; Total: Total; Total: Total; Mother's age at birth: < 20; Region: Boyacá ...
  - values=99.5/96.4; 96.5/99.5; 99.5/96.2; 99.3/96; 97.7/99.6 -- 228 cells published under >1 DataId; CONFLICTING values/denominators
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=RH_ANCS_W_BLP&surveyIds=CO2010DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=RH_ANCS_W_BLP&surveyIds=CO2010DHS&breakdown=national&f=html)
- **CO2010DHS** / `CH_DIFP_C_FAL` (Feeding practices during diarrhea: ORT and continued feeding) / Total: Total; Total: Total; Region: Boyacá; Education: Higher; Region: Nariño ...
  - values=37.8/52.4; 36.5/52; 53/36; 62.2/46.1; 39/29.5 -- 154 cells published under >1 DataId; CONFLICTING values/denominators
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_DIFP_C_FAL&surveyIds=CO2010DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_DIFP_C_FAL&surveyIds=CO2010DHS&breakdown=national&f=html)
- **BD2022DHS** / `PR_DESL_W_UNW` (Number of currently married women (unweighted)) / Region: ..Dhaka; Region: Barishal; Region: Barishal; Region: ..Rangpur; Region: ..Rangpur ...
  - values=583/583; 16/16; 413/413; 134/134; 542/542 -- 64 cells published under >1 DataId; identical copies
  - class=ANOMALY final=ANOMALY
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=PR_DESL_W_UNW&surveyIds=BD2022DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=PR_DESL_W_UNW&surveyIds=BD2022DHS&breakdown=national&f=html)
- **KE2022DHS** / `WS_HNDW_H_NUM` (Number of households) / Total: Total; Region: Western; Wealth quintile: Fourth; Region: ..Kericho; Region: ..Marsabit ...
  - values=36104/37911; 3097/3616; 8668/9043; 748/746; 155/171 -- 62 cells published under >1 DataId; CONFLICTING values/denominators
  - class=ERROR final=ERROR; live re-check: confirmed
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=WS_HNDW_H_NUM&surveyIds=KE2022DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=WS_HNDW_H_NUM&surveyIds=KE2022DHS&breakdown=national&f=html)
- **BD2022DHS** / `HC_YTHC_B_PCT` (Percentage of young people) / Region: ..Mymensingh; Region: Khulna; Region: ..Dhaka; Region: ..Dhaka; Region: ..Chattogram ...
  - values=8.6/8.6; 10.3/10.3; 24.8/24.8; 24.2/24.2; 20.2/20.2 -- 32 cells published under >1 DataId; identical copies
  - class=ANOMALY final=ANOMALY
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_YTHC_B_PCT&surveyIds=BD2022DHS&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_YTHC_B_PCT&surveyIds=BD2022DHS&breakdown=national&f=html)

## X2  (31 flags; 23 not explained by a caveat)

- **(catalogue)** / `HC_LTFL_H_DKM` (Households with missing information for the lighting technology) / 
  - Households with missing information for the heating fuel || Households with missing information for the heating technology || Households with missing information for the lighting technology -- 3 catalogue entries share this IndicatorId; labels differ
  - class=ERROR final=ERROR
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_LTFL_H_DKM&surveyIds=(catalogue)&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=HC_LTFL_H_DKM&surveyIds=(catalogue)&breakdown=national&f=html)
- **(catalogue)** / `CH_ARSS_C_NGO` (Among children with symptoms of ARI, advice or treatment sought from a private medical sector (ngo) facility) / 
  - Among children with symptoms of ARI, advice or treatment sought from a other ngo medical sector facility || Among children with symptoms of ARI, advice or treatment sought from a private medical sector (ngo) facility -- 2 catalogue entries share this IndicatorId; labels differ
  - class=ERROR final=ERROR
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_ARSS_C_NGO&surveyIds=(catalogue)&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_ARSS_C_NGO&surveyIds=(catalogue)&breakdown=national&f=html)
- **(catalogue)** / `CH_DIFP_C_FAL` (Feeding practices during diarrhea: ORT and continued feeding) / 
  - Feeding practices during diarrhea: Continued feeding, and ORT and/or increased fluids || Feeding practices during diarrhea: ORT and continued feeding -- 2 catalogue entries share this IndicatorId; labels differ
  - class=ERROR final=ERROR
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_DIFP_C_FAL&surveyIds=(catalogue)&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CH_DIFP_C_FAL&surveyIds=(catalogue)&breakdown=national&f=html)
- **(catalogue)** / `CN_FDBF_C_EGG` (Breastfeeding children receiving eggs) / 
  - Breastfed children eating eggs || Breastfeeding children receiving eggs -- 2 catalogue entries share this IndicatorId; labels differ
  - class=ERROR final=ERROR
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_FDBF_C_EGG&surveyIds=(catalogue)&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_FDBF_C_EGG&surveyIds=(catalogue)&breakdown=national&f=html)
- **(catalogue)** / `CN_FDNB_C_EGG` (Non-breastfeeding children receiving eggs) / 
  - Non-breastfed children eating eggs || Non-breastfeeding children receiving eggs -- 2 catalogue entries share this IndicatorId; labels differ
  - class=ERROR final=ERROR
  - https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_FDNB_C_EGG&surveyIds=(catalogue)&breakdown=background&f=html  (Total: https://api.dhsprogram.com/rest/dhs/data?indicatorIds=CN_FDNB_C_EGG&surveyIds=(catalogue)&breakdown=national&f=html)
