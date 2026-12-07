# Independent verification: confirmed root causes, rejected flag families, prior reports

Verifier: an independent adversarial pass over `out/flags.parquet` (2026-12-07). Scripts are in `verify/`:
`sample.py` (seeded sample, seed 20261207), `fetch_sample.py` + `livecheck.py` (live re-fetch), `classify.py`
(rule-based family assignment for all final-error flags, with rules taken from the hand checks), `verdicts.py`
(writes `verdicts.csv` and `precision.csv`), `extent.py` (extent beyond the flags), `pdf.py`/`find.py` (final-report
text; the PDFs were deleted after `pdftotext`, and the text files are kept in `verify/reports/`).

API link pattern (live, html): `https://api.dhsprogram.com/rest/dhs/data?indicatorIds=<ID>&surveyIds=<SURVEY>&breakdown=background&f=html`
(Total row: `breakdown=national`). Below this is written `API(<ID>, <SURVEY>)`.

## Sample and live re-check
- 393 flags were sampled: 40 per check for A2/B1/B1w/B2/B3/C1/C2/C3 (final ERROR/LIKELY ERROR), 15 each for X1 and X2 errors, 15 X1 anomalies, all 8 X2 anomalies, and 10 each for D1 and D2.
- Live re-fetch: for all 370 non-catalogue flags, every DataId cited in the flag is still served with identical Value, DenominatorWeighted and DenominatorUnweighted (`livecheck.csv`: 370/370 confirmed). No flag is a snapshot artefact.
- Final-report comparisons: 30 tables in 27 reports, 27 of them conclusive (listed per root cause below). Three were inconclusive: the ZW1994 report has no completed-secondary split; the SN2019 continuous report has no FGM table; the LK1987 report has no teenage-pregnancy-by-education table.

## Precision (verify/precision.csv)
| check | class | n | true | false | uncertain | precision | flags in population |
|---|---|---|---|---|---|---|---|
| A2 | ERROR | 40 | 40 | 0 | 0 | 1.00 (0.63 if the 15 MeasurementType-metadata flags are not counted as value errors) | 210 |
| B1 | ERROR | 40 | 6 | 34 | 0 | 0.15 | 7,355 |
| B1w | ERROR | 40 | 1 | 39 | 0 | 0.03 | 8,405 |
| B2 | ERROR | 40 | 27 | 13 | 0 | 0.68 | 247 |
| B3 | LIKELY ERROR | 40 | 24 | 15 | 1 | 0.60 | 1,950 |
| C1 | ERROR | 40 | 3 | 37 | 0 | 0.08 | 1,178 |
| C2 | ERROR | 40 | 40 | 0 | 0 | 1.00 (all 40 flags = 1 survey, 1 root cause) | 40 |
| C3 | ERROR | 40 | 40 | 0 | 0 | 1.00 (7 surveys, 1 root cause, ≤0.9 pt) | 43 |
| X1 | ERROR | 15 | 15 | 0 | 0 | 1.00 | 1,669 |
| X2 | ERROR | 15 | 10 | 5 | 0 | 0.67 | 23 |
| X1 | ANOMALY | 15 | 0 | 15 | 0 | 0 (benign identical duplicates) | 9,714 |
| X2 | ANOMALY | 8 | 5 | 3 | 0 | (identical labels hiding conflicting series: WS_HNDW_*, CN_FDBF_C_UNW) | 8 |
| D1 | ANOMALY | 10 | 0 | 6 | 4 | 0 | 503 |
| D2 | ANOMALY | 10 | 0 | 10 | 0 | 0 | 20 |

## Confirmed root causes (rule-based extent over all final-error flags: `classified.parquet`)

### RC1. Residence rows built on a subset of the sample (DHS-I to IV-era surveys)
- **What is wrong:** in older surveys the Urban/Rural rows of child nutrition (CN_NUTS), maternal anthropometry (AN_NUTS) and breastfeeding (CN_BRFI) indicators either cover only part of the sample, or carry Value 0 with no unweighted N. Region and education rows of the same indicator add up correctly.
- **Extent:** 895 flags (B1 321, B1w 214, B2 93, B3 267) in 49 surveys and 35 indicators; 852 of them have strong evidence (shortfall over 5%, or zero values).
- **Examples:**
  - TZ1992DHS AN_NUTS_W_SHT: Urban N 256 and Rural N 698 against a Total of 5,238. FR45 Table 9.11 (PDF p131) gives Dar es Salaam 272, other urban 899 and rural 3,921. API(AN_NUTS_W_SHT, TZ1992DHS).
  - GH1993DHS CN_NUTS_C_HA3: Urban 486 + Rural 959 = 1,445 against 1,819. The 374 missing children are exactly the "Northern, Upper West, Upper East" region. FR59 Table 9.5 (p140) gives Urban 521 and Rural 1,298. Ever-breastfed is 89.1 (urban) and 70.3 (rural) against a Total of 97.6; FR59 Table 9.1 (p135) gives 97.7 and 96.9.
  - BD1997DHS CN_NUTS_C_WA2: Urban 337 + Rural 2,942 against 4,748. FR88 Table 9.5 (p162) gives 448 and 4,339.
  - VN1997DHS CN_BRFI_C_EVR: Urban 0.0 and Rural 0.0 against a Total of 98.6. FR104 Table 9.1 (p127) gives 94.3 and 98.3.
  - BR1996DHS CN_BRFI_C_EVR: Urban 80.3 and Rural 85.8 against a Total of 94.0. FR77 Tabela 9.1 (p168) gives 92.9 and 91.6.
  - TZ1996DHS CN_BRFI_C_1HR: 3.8 and 1.5 against 57.3. FR83 Table 9.1 (p148) gives 67.3 and 56.8.
- **Why it can't be a convention:** both residence categories are below the Total (or the Ns cover 5–80% of it), and the reports show complete residence breakdowns.
- **Likely cause:** the residence recode is missing or mis-mapped for part of the clusters (for example, capital/other-urban/rural schemes collapsed incorrectly).
- **Users affected:** STATcompiler urban/rural stunting, wasting and breastfeeding trends; equity analyses (WHO HEAT, UNICEF urban–rural disaggregation); JME secondary inputs.

### RC2. Sample-implementation subgroup rows use interviewed respondents as the denominator
- **What is wrong:** SV_RESI_* residence and region rows report 100% interview rates (and 0% refusal, not-at-home and so on), while the Total row is correct.
- **Extent:** 318 flags in 10 surveys. In the full data, Urban and Rural are both 100 for SV_RESI_M_INT (men) in **33 surveys** whose Total is below 99, and 133 subgroup rows are at 100% across 56 surveys.
- **Examples:**
  - MV2016DHS SV_RESI_M_INT: Urban/Rural 100/100 (N 628/3,714) against a Total of 68.5. FR349 Table 1.1 (p43) gives 51.1 (Malé, 1,228 eligible) and 72.7. API(SV_RESI_M_INT, MV2016DHS).
  - PG2017DHS: 100/100 against 80.2. FR364 Table 1.1 (p40) gives 74.8/82.2.
  - AF2015DHS SV_RESI_M_ORR: 95.7/98.4 against 89.3. The household rate × 100% is used.
- **Why it can't be a convention:** the N published for the subgroups equals the number interviewed, not the number eligible.
- **Users affected:** survey-quality metadata and nonresponse analyses.

### RC3. Denominator fields attached from the wrong base
- **(a) Household indicators carry de jure population Ns.** HC_CKPL_H_* (place for cooking) values are household percentages but their Ns are population counts. NG2024DHS HC_CKPL_H_OUT: values 29.6/50.1/39.7 match the household columns of FR395 Table 2.2 (p64), but the Ns 82,551/98,846/181,397 are that table's *population* counts; the households are 20,324/19,723/40,047. This makes the API's own weighted mean disagree with its Total (39.7 against 40.8 from the published parts). Extent: 151 survey×indicator pairs in 22 surveys (H Total N = P Total N), giving 161 flags.
- **(b) FGM-among-girls indicators.** FG_PFCG_C_GC1–GC4 all carry one shared denominator that is not the number of girls. In SN2017 the N is 1,956, while the API's own FG_PFCG_C_NM4 gives 14,008 girls aged 0–14. Values agree with FR345 Table 17.5 (p368: urban 6.2, rural 18.7, total 13.9). Extent: 33 of 35 surveys; 281 flags.
- Values are right; anyone who re-weights or pools the data with the published Ns gets wrong results. API(HC_CKPL_H_OUT, NG2024DHS), API(FG_PFCG_C_GC4, SN2017DHS).

### RC4. DV_FMVL Age (5-year) 15–19 row: unweighted N misaligned
- **What is wrong:** DenominatorUnweighted of the "Age (5-year groups) 15-19" row equals the "Age (10-year groups) 20-29" row. The 15–17 + 18–19 rows give the correct figure. CD2023DHS DV_FMVL_W_PAS: 3,708 against the correct 1,868. API(DV_FMVL_W_PAS, CD2023DHS).
- **Extent:** in the full data, 648 survey×indicator×period cases across **132 surveys**, all DV_FMVL_* (5 indicators); 593 of them were flagged. No other indicator family shows the pattern.
- **Why it can't be a convention:** it is a pure row misalignment. No report shows unweighted Ns, so the evidence is internal.
- **Users affected:** domestic-violence (SDG 5.2) analysts using unweighted Ns for suppression or precision rules.

### RC5. Ever-married samples: some subgroup rows are not adjusted with all-women factors
- **What is wrong:** the Total, residence and region rows of all-women indicators (teenage pregnancy FE_TNPG, FE_FRTY) are adjusted to all women, but the education rows (LK1987, PK1991, IA1999) or wealth rows (NP2001, where no wealth factor exists) are among ever-married teens only.
- **Examples:**
  - PK1991DHS FE_TNPG_W_PRG: education rows 14.5/11.3/13.6 (N 347/47/34) against a Total of 3.5 (N 1,720). FR29 Table 4.13 (p76) gives 5.0/2.1/2.1 with N 1,007/248/256.
  - NP2001DHS FE_TNPG_W_CBR: wealth rows 46.5–58.7 against a Total of 21.4. FR132 Table 4.10 (p87) gives every subgroup at 8–41% and N 2,335; the report has no wealth breakdown.
- **Extent (rule-based upper bound):** 266 flags in 38 surveys and 11 indicators.
- **Why it can't be a convention:** the documented convention is to adjust with factors or to restrict the indicator to ever-married women. Publishing both bases under one indicator label is neither. (Small N mismatches caused by applying different factors to different characteristics *are* a convention; see the rejected families.)
- **Users affected:** adolescent-fertility series (SDG 3.7.2 context) in South Asia and the Middle East.

### RC6. Numerator restricted to a sub-population but denominator covers everyone
- **KE2014DHS HC_SMKH_*:** the smoking-in-home question was asked only in households that got the full questionnaire (17,360), but the API divides by all 36,430 households. Daily is 5.8 and never is 40.5; FR308 Table 2.3 (p43) gives 12.1 and 85.0. The distribution sums to 47%.
- **PE2012DHS HC_LVAR_C_*:** living arrangements are counted for children under 15 but divided by children under 18. The API's own HC_LVAR_C_TOT is 81.6–83.5, and the Age 15–17 rows are all 0. Both parents: 60.2 (2nd quintile); FR284 Cuadro 1.9 (p52) gives 72.2 (and 71.1 overall).
- **Extent:** 71 flags in 2 surveys and 3 families.

### RC7. One IndicatorId carries two different indicators (catalogue ID collisions)
- **What is wrong:** RH_ANCS_W_* ("of ANC" and "of all" women), CH_DIFP_C_FAL (two definitions), WS_HNDW_{H,P}_{NUM,UNW}, CN_FDBF_C_UNW, CH_ARSS_C_NGO and HC_LTFL_*_DKM each publish two series per cell under one ID. Both rows have IsPreferred=1 and the same CharacteristicId; only the free-text `Indicator` label (identical for WS_HNDW) tells them apart.
- **Example:** CO2010DHS RH_ANCS_W_BLP, Total 5-year: 99.5 (N 12,854) and 96.5 (N 13,254). FR246 (p274) shows 99.5 among women with ANC, N 12,854. API(RH_ANCS_W_BLP, CO2010DHS).
- **Extent:** 1,669 X1 survey×indicator pairs in 215 surveys and 20 IDs; about 129k cells published under more than one DataId; plus 23 conflicting catalogue IDs.
- **Why it can't be a convention:** the API field documentation states that "each indicator will always have a unique ID". Any query by ID returns two preferred values.
- **Related catalogue defect:** DV_PPSV_W_NUM and DV_PPSV_W_UNW (counts) carry MeasurementType=Percent, the only 2 of 1,003 type-D/U indicators to do so (87 A2 flags in 21 surveys).
- **Users affected:** every API consumer of ANC-content indicators (Countdown 2030, WHO ANC tracking) and WASH handwashing denominators (JMP).

### RC8. Composite "knowledge of X" indicators computed as a sum instead of a union
- **What is wrong:** values above 100%:
  - BF2021DHS FP_KMTM_W_INJ: 159.1 (injectables + Sayana Press). The report is 31.7 MB and was not downloaded.
  - PH2008DHS FP_KMTU_W_OMD: 110.3. FR224 Table 5.1 (p78) lists patch 15.4, mucus 26.2, BBT 25.8, symptothermal 14.7 and SDM 28.1; their sum is 110.2.
  - RW2008DHS FP_KMTM_M_OTR: 119.1. FR215 Table 5.1 (p58) has no method above 99.5.
  - Also DR1999 (female condom) and PH2022.
- **Extent:** 13 cells above 100 in 5 surveys and 12 indicators. The same construction must also inflate the many cells that stay below 100; those cannot be detected.
- **Users affected:** family-planning knowledge series (FP2030 and UN Population Division inputs).

### RC9. Partial recalculation: "any method" recalculated, "not currently using" not
- **What is wrong:** ANY drops folk or other methods, but NCU is unchanged, so ANY + NCU is below 100. The API's own FP_CUSM_W_TOT is 99.7 for JO2007.
- **Examples:**
  - JO2007DHS urban: ANY 57.8. FR209 Table 5.4 (p70) gives 58.1 any, 0.3 folk, 41.9 not using.
  - HN2011DHS El Paraíso: ANY 77.0 / NCU 22.7. FR274 Cuadro 7.3 (p178) gives 77.3 / 22.7.
- **Extent:** 43 flags in 7 surveys; at most 0.9 points. Low materiality, but the recalculation is internally inconsistent: under the standard definition, NCU should absorb the dropped users.

### RC10. Single-survey construction errors in composite or distribution indicators
- **DR1996DHS CH_DIAT_C_ORI** ("ORT or increased fluids") equals CH_DIAT_C_ORT in every cell. It is therefore below "increased fluids" in all 40 C2 cells (Total 13.8 against 15.2). FR82 Cuadro 8.15 (p181) gives ORT 39.1 and more fluids 43.2, so ORT-or-fluids = 100 − 41.7 = 58.3. The API rows also show 66.7% "don't know/missing", because a 24-hour question is re-based to a 2-week recall.
- **IA1993DHS RH_ANCP_W_MIS** (48.8%) double-counts the women with no ANC (48.3%), so RH_ANCP_W_TOT is about 148% in 92 cells. The other members sum to 99.5. FRIND1 is 90 MB and was not downloaded.
- **ET2000DHS:** 'No education' rows are absent, and "No education or primary" equals "Primary" (N 1,280 of 10,503), dropping the majority group. FR118 (p176–177) shows no-education mothers as the majority (50% of their children stunted). 43 flags across 14 indicators.

### RC11. Undefined or impossible derived statistics published instead of suppressed
- **CM_ECMR_C_PNX** (relative error of postneonatal mortality) is negative, down to −99.5 (MA2003, Education: Higher), in 17 cells in 14 surveys. In every case the PNN rate in the cell is 0, so SE/R is undefined. API(CM_ECMR_C_PNX, MA2003DHS).
- **CD2023DHS SV_INTV_M_MNI** gives a mean men's interview duration of −8 minutes (Tshopo, N 3).

## Rejected families (false positives or documented conventions), with reasons the published report can state
1. **HA_CHVT_\* subgroup Ns exceed the Total (B1, about 4,700 flags).** The comparator was the "Total 15-49" row, while residence, education and wealth rows cover the full eligible male range (15–54/59/64). A background "Total" row matching the sum is often published (1,819 flags matched exactly). This is the 15–49 convention. Caveat: in HT2016 the subgroup rows sum to 9,130 men, matching neither the 15–49 (8,249) nor the 15–64 (9,995) Total in FR326 Table 15.1 (p325), so the age base of subgroup rows is undocumented.
2. **Age-restricted Totals (B1w, about 1,970 flags: MA_MBAG, FE_BBAG, SX_SBAG).** The Total is women/men 25–49 (or 20–49), and the 15–19 and 20–24 rows are shown separately. The layout is identical to KE2014 FR308 Table 4.5 (p89).
3. **Count indicators of type U/D (B1w, 5,240 flags: HA_AFSY_*_UN*, CH_KORS_W_UNW, HA_MINJ_W_UN1, …).** Their DenominatorWeighted field holds small undocumented numbers and is not a denominator, so additivity does not apply. Worth a metadata note to DHS, but it is not a value error.
4. **Ever-married-sample artefacts.** (a) All-women factors differ by characteristic, so N mismatches of 25% or less are expected (824 flags). (b) CEB and maternity rows come from the ever-married interview, while the biomarker Total covers all women (134 flags).
5. **Children of non-interviewed mothers.** Mother's-education rows sum to the "Mother interviewed" N (for example NM2013: 1,518 of 2,281); 700 flags.
6. **PK2006 design.** The wealth index exists only in the long-questionnaire subsample; weighted Ns add up (359 flags).
7. **B3/B2 gaps small enough to be explained by an unpublished missing group or by rounding** (735 flags).
8. **C1 under-sums of 90 points or more.** These are unpublished "Missing/don't know" categories, verified in PG2017 FR364 Table 15.2.2 (p303; Missing 4.1) and SZ2006 FR202 Table 3.5.1 (p65; Missing 5.8); 767+ flags.
9. **C1 checker-family artefacts:**
   - HC_HTTC includes the subtotal "manufactured space heater" = with + without chimney (all heating-technology over-sums, 107 flags).
   - FP_DMKP uses the 'jointly' sub-items instead of MJN.
   - FI_OCFI members have all symptomatic women as denominator.
   - NG20xx cooking fuel lacks DHS-8 members (for example GBP).
   - MR2000 "Koranic only" (20.6% urban, FR127 Table 2.11 p48) is not a standard member; the API Total of 79.4 discloses this.
10. **X1 identical duplicates (9,714).** These are the same cell under two region schemes (for example Nairobi as province and county) with identical values. They are benign, though they double-count if summed.
11. **X2 cosmetic relabels** (CN_FDBF/FDNB EGG, OTH, VTA): old and new wording of the same concept, with no conflicting data.
12. **D2 (all 20).** Different surveys with the same sample size (normalised weights, so Nw = Nu) and a coincident 1-decimal value. Other indicators differ. For example, LB2011 MIS12 (p22) confirms 4,162 households.
13. **D1.** These are mostly genuine change: IPTp scale-up, implant knowledge, and GM2013 handwashing 10.1%, which FR289 (p38) confirms. Four remain UNCERTAIN: JO CM_HRFR_C_A18 1.47 → 0.15 → 1.39 (small cells); ZW1994 completed secondary 0.2%; MD1992 FP_NDYU_W_UNS.

Unresolved (no rule; not counted either way): about 520 B flags and 20 C1 flags (`classified.parquet`, family `UNRESOLVED_*`).

## Prior reports (web and DHS user-forum search, 2026-12-07)
- No prior public report was found for any of RC1–RC11. Forum thread pages (`userforum.dhsprogram.com/pdf.php?...`) return HTTP 403 to automated fetches, so only search-engine snippets could be read. Topics needing a manual forum search: residence breakdowns, SV_RESI 100%, RH_ANCS duplicates, knowledge over 100%, and FE_TNPG in ever-married surveys.
- Related context found:
  - The DHS API field documentation (`https://api.dhsprogram.com/rest/dhs/indicators/fields`) states that each indicator "will always have a unique ID", which RC7 contradicts.
  - The STATcompiler "About the data" page (`https://www.dhsprogram.com/data/STATcompiler-comparability.cfm`) documents recalculation to standard definitions and the MMR caveat. Neither covers RC1–RC11.
  - A Feb-2023 forum thread (msg=26130) has DHS staff acknowledging a STATcompiler denominator mismatch and promising a correction; its indicator could not be read.
  - Forum snippets mention that a staffer explained "two indicators with the same numerator but different denominators" may coexist (a related but undocumented ID policy), and that a user saw different CH_DIAT_C_ORZ values for one survey after a DenominatorWeighted change.
  - Forum threads on all-women factors note that some early ever-married surveys lack a wealth factor, which is consistent with the RC5 mechanism.
