import pandas as pd
E = pd.read_parquet('classified.parquet').set_index('flag_idx')
S = pd.read_parquet('sample.parquet')
LC = pd.read_csv('livecheck.csv', index_col=0)['live']
S['family'] = S.flag_idx.map(E.family)
T, F, U = 'TRUE ERROR', 'FALSE POSITIVE', 'UNCERTAIN'
R = {  # family -> verdict, reason, report evidence (where checked)
 'RC01_knowledge_composite_sum_over_100': (T, 'composite "knowledge of X" computed as a SUM of component-method percentages (union needed); >100% impossible', 'PH2008 FR224 Table 5.1 p78 (SAUW other modern methods listed separately; their sum 110.2 = API 110.3); RW2008 FR215 Table 5.1 p58 (no married-men method >99.5; API 119.1)'),
 'RC02_undefined_relative_error_negative': (T, 'postneonatal rate in the cell is 0 (CM_ECMR_C_PNR=0); relative error SE/R is undefined but published as a large negative number', ''),
 'RC04_IA1993_noANC_counted_as_missing': (T, 'IA1993: women with no ANC are also counted in "provider: missing" (48.8% ~ no-ANC 48.3%), so the distribution Total is ~148%', 'final report FRIND1 is 90 MB (not downloaded); internal: members excl. MIS sum to 99.5'),
 'RC12b_catalogue_measurementtype': (T, 'catalogue metadata error: count indicator (IndicatorType D/U) labelled MeasurementType=Percent (only 2 of 1,003 D/U indicators); values themselves are counts and fine', ''),
 'RC14_negative_interview_duration': (T, 'negative mean interview duration (minutes) is impossible', ''),
 'FP_15_49_comparator': (F, '15-49 convention: Total row is 15-49 while subgroup rows cover the full eligible age range (men 15-54/59/64)', 'HT2016 FR326 Table 15.1 p325 (Ensemble 15-49 = 8,249; 15-64 = 9,995)'),
 'FP_alt_total_row': (F, 'a second published Total row (full age range / "Total") equals the subgroup N sum; checker compared against the 15-49 Total', ''),
 'FP_age_restricted_total': (F, 'documented convention: Total refers to women/men 25-49 (or 20-49) while 5-year rows 15-19/20-24 are also shown', 'KE2014 FR308 Table 4.5 p89 (identical layout; Total = 25-49, N 19,524)'),
 'FP_count_indicator': (F, 'count indicator (type U/D): its DenominatorWeighted field is not a denominator (small undocumented numbers), so additivity does not apply', ''),
 'FP_EM_all_women_factor_Ns': (F, 'ever-married sample: all-women factors inflate N differently by characteristic; small N mismatches are a documented artefact', ''),
 'FP_EM_interview_subpopulation': (F, 'ever-married sample: CEB/maternity status come from the interview of ever-married women; the biomarker Total also covers never-married women', ''),
 'FP_design_wealth_subsample': (F, 'PK2006 design: wealth index only for the long-questionnaire subsample; weighted Ns add up, only unweighted counts differ', ''),
 'FP_mother_not_interviewed': (F, "children of non-interviewed mothers have no mother's education; subgroup N equals the 'Mother interviewed' N", ''),
 'FP_mother_not_interviewed_likely': (F, "child-level indicator; shortfall consistent with children whose mother was not interviewed", ''),
 'FP_missing_group_can_explain': (F, 'unpublished missing group is large enough to explain the weighted-mean gap', ''),
 'FP_rounding_or_missing_small': (F, 'exceedance <=0.3 pt explainable by rounding / unpublished missing group', ''),
 'RC05_old_survey_residence_rows': (T, 'Residence rows computed on a subset of the sample (Ns far below the Total, or zero values / missing unweighted N); values contradict the final report', 'TZ1992 FR45 Table 9.11 p131; GH1993 FR59 Table 9.5 p140 & Table 9.1 p135; BD1997 FR88 Table 9.5 p162; BR1996 FR77 Tabela 9.1 p168; VN1997 FR104 Table 9.1 p127; TZ1996 FR83 Table 9.1 p148'),
 'RC06_EM_unadjusted_subgroups': (T, 'ever-married sample: Total/residence/region rows use all-women factors but these subgroup rows are among ever-married teens only (not adjusted); incompatible bases in one indicator', 'PK1991 FR29 Table 4.13 p76 (by education N 1,007/248/256, pregnant 5.0/2.1/2.1; API 347/47/34 and 14.5/11.3/13.6); NP2001 FR132 Table 4.10 p87 (all subgroups 8-32%, N 2,335; API wealth rows 46-59%)'),
 'RC07_wrong_denominator_attached': (T, 'denominator fields belong to another base (household indicator carries de jure population Ns; FGM-girls indicators carry one shared N unrelated to number of girls)', 'NG2024 FR395 Table 2.2 p64 (households 20,324/19,723/40,047 vs API Ns 82,551/98,846/181,397 = population); SN2017 FR345 Table 17.5 p368 (values match; API N 1,956 vs 14,008 girls 0-14 in API FG_PFCG_C_NM4)'),
 'RC08_sample_implementation_subgroups': (T, 'sample-implementation subgroup rows use interviewed respondents as denominator, so subgroup response rates are 100% (refusal etc. 0%)', 'MV2016 FR349 Table 1.1 p43 (men Malé 51.1, other atolls 72.7; API 100/100); PG2017 FR364 Table 1.1 p40 (men 74.8/82.2; API 100/100)'),
 'RC09_dv_age_unweighted_N_misaligned': (T, 'unweighted N of Age(5-year) 15-19 row equals the Age(10-year) 20-29 row (misaligned); 15-17 + 18-19 rows give the right N', ''),
 'RC13_ET2000_no_education_dropped': (T, "ET2000: 'No education' rows missing and 'No education or primary' equals 'Primary' only (majority group dropped)", 'ET2000 FR118 p176-177 (no-education is the majority; children of no-education mothers 50% stunted)'),
 'FP_country_category_unmapped': (F, 'country-specific category (Koranic schooling only) not part of the standard members; values match the report and the API distribution Total discloses it', 'MR2000 FR127 Table 2.11 p48 (Coranique seulement 20.6% urban; API urban members sum 79.4)'),
 'FP_family_includes_subtotal': (F, 'checker family includes a subtotal (manufactured space heater = with + without chimney)', ''),
 'FP_family_incomplete_DHS8_categories': (F, 'checker family lacks DHS-8 fuel members (e.g. HC_CKFL_*_GBP)', 'NG2024 FR395 Table 2.2 p64'),
 'FP_family_member_choice': (F, "checker used the 3 'jointly' sub-items instead of MJN; sub-items have an unpublished remainder; MWF+MJN+MHS+OTH = 100", ''),
 'FP_family_not_distribution': (F, 'members share the denominator of all women with symptoms (incl. untreated); not a distribution', ''),
 'FP_unpublished_missing_category': (F, "the report distribution has a 'Missing/don't know' column not published as an API member", 'PG2017 FR364 Table 15.2.2 p303 (Missing 4.1 for 15-19 women); SZ2006 FR202 Table 3.5.1 p65 (Missing 5.8, lowest quintile)'),
 'RC10_denominator_wider_than_numerator': (T, 'numerator restricted to a sub-population but denominator covers the whole population (KE2014 smoking asked only in full-questionnaire households; PE2012 living arrangements: <15 numerators over <18 denominator)', 'KE2014 FR308 Table 2.3 p43 (daily 12.1 / never 85.0, N 17,360 full-questionnaire hh; API 5.8 / 40.5 over 36,430); PE2012 FR284 Cuadro 1.9 p52 (both parents 71.1%, quintil 2 72.2%; API 60.2%)'),
 'RC11_DR1996_ORT_or_fluids_equals_ORT': (T, "DR1996: 'ORT or increased fluids' equals 'ORT' in every cell (increased fluids not included), so it is below 'increased fluids'", 'DR1996 FR82 Cuadro 8.15 p181 (TRO 39.1, more fluids 43.2, neither 41.7 -> ORT-or-fluids 58.3)'),
 'RC15_partial_recalculation_any_vs_notusing': (T, "'any method' recalculated (folk/other methods dropped) but 'not currently using' not, so they sum to <100; API distribution Total also <100", 'JO2007 FR209 Table 5.4 p70 (urban any 58.1/not using 41.9; API ANY 57.8); HN2011 FR274 Cuadro 7.3 p178 (El Paraiso 77.3/22.7; API 77.0)'),
 'RC12_indicatorid_collision': (T, 'one IndicatorId carries two different indicators (e.g. ANC content "of all" vs "of ANC"); both IsPreferred=1 for the same cell', 'CO2010 FR246 ANC-content table p274 (BP measured among women with ANC 99.6/99.1/99.5, N 12,854 = API "of ANC" rows; API "of all" rows 97.6/93.2/96.5 under the same ID)'),
}
over = {  # flag_idx -> verdict, reason, evidence
 90071: (F, 'EM survey, child anemia by mother education: 25% of children have non-interviewed mothers (unpublished group)', ''),
 90034: (F, "children of non-interviewed mothers (edu N = 'Interviewed' N 1,518 of 2,281)", ''),
 90116: (F, "children of non-interviewed mothers (edu N = 'Interviewed' N 1,518 of 2,281)", ''),
 90158: (F, 'child-level; 26% shortfall = children of non-interviewed mothers', ''),
 89855: (T, RC := R['RC08_sample_implementation_subgroups'][1], ''),
 90913: (U, 'gap 0.19 pt with 12 unclassified women (max shift 0.13); cannot be resolved from published data', ''),
 93018: (F, 'gap 0.15 vs tol 0.105; 3 missing-education cases + rounding explain it', ''),
 # D1
 110107: (U, 'risk ratio for births to mothers <18 jumps 1.47 -> 0.15 -> 1.39 (JO2002/07/09); small cells, no N published', ''),
 110106: (U, 'same series as above', ''),
 109994: (F, 'rare event (first sex by 15 among men), small numbers; plausible change', ''),
 109956: (F, 'IPTp scale-up 2006 -> 2012 (BJ2017 50.3 continues trend)', ''),
 109959: (F, 'IPTp scale-up 2004 -> 2014', ''),
 109730: (U, "ZW1994 'completed secondary' 0.2% vs 24.5% in 1999; report Table 2.10 (FR62 p43) only shows secondary+ so cannot settle; likely country-specific coding", 'ZW1994 FR62 Table 2.10 p43 (inconclusive)'),
 110001: (F, 'GM2013 value confirmed by report: place for handwashing observed in 10.1% of households', 'GM2013 FR289 p38 handwashing table (Total 10.1, urban 14.9, rural 3.1)'),
 110146: (F, 'genuine trend in implant knowledge (CD2023 76.0)', ''),
 109864: (U, 'unmet need for spacing among SA unmarried youth 2.6 -> 30.4; revised-definition recalculation suspected for MD1992', ''),
 110015: (F, 'plausible change in water source categories over 15 years', ''),
}
for k in S[S.check == 'D2'].flag_idx:
    over[k] = (F, 'two different surveys with the same sample size (weights normalised, so Nw=Nu) and a coincident 1-decimal value; other indicators differ', 'LB2011 MIS12 p22 confirms 4,162 households interviewed' if 'LB20' in S.set_index('flag_idx').survey[k] else '')
cos = {'CN_FDBF_C_EGG','CN_FDBF_C_OTH','CN_FDBF_C_VTA','CN_FDNB_C_EGG','CN_FDNB_C_OTH','CN_FDNB_C_VTA'}
conf = {'WS_HNDW_H_NUM','WS_HNDW_H_UNW','WS_HNDW_P_NUM','WS_HNDW_P_UNW','CN_FDBF_C_UNW'}
rows = []
for _, r in S.iterrows():
    k = r.flag_idx
    if k in over: v, why, ev = over[k]; fam = r.family if isinstance(r.family, str) else r.check + '_manual'
    elif r.check == 'X2':
        if r.indicator in cos: v, why, ev, fam = F, 'cosmetic relabel (old/new wording of the same indicator); no conflicting data under the ID', '', 'FP_cosmetic_relabel'
        elif r.class_final == 'ANOMALY' and r.indicator not in conf: v, why, ev, fam = F, 'duplicated catalogue row with identical label; data identical', '', 'FP_identical_duplicate'
        elif r.class_final == 'ANOMALY': v, why, ev, fam = T, 'identical catalogue label hides two different series: conflicting values under this ID in X1 (e.g. KE2022 36,104 vs 37,911 households)', '', 'RC12_indicatorid_collision'
        else: v, why, ev, fam = (T,) + R['RC12_indicatorid_collision'][1:] + ('RC12_indicatorid_collision',)
    elif r.check == 'X1' and r.class_final == 'ANOMALY':
        v, why, ev, fam = F, 'identical duplicate rows (same region published under two region schemes, e.g. Nairobi province/county); values agree', '', 'FP_identical_duplicate'
    else:
        fam = r.family; v, why, ev = R[fam]
    rows.append(dict(flag_idx=k, stratum=r.stratum, check=r.check, class_final=r.class_final, survey=r.survey, indicator=r.indicator,
                     characteristic=r.characteristic, values=r['values'], live_recheck=LC.get(k, 'n/a (catalogue)'),
                     family=fam, verdict=v, reason=why, report_evidence=ev))
V = pd.DataFrame(rows); V.to_csv('verdicts.csv', index=False)
pop = pd.read_parquet('../out/flags.parquet').assign(stratum=lambda d: d.check + ':' + d.class_final.map({'ERROR':'final_error','LIKELY ERROR':'final_error','ANOMALY':'anomaly'}))
P = V.groupby(['check', 'stratum']).verdict.value_counts().unstack(fill_value=0)
for c in (T, F, U):
    if c not in P: P[c] = 0
P = P[[T, F, U]].reset_index()
P['n'] = P[[T, F, U]].sum(axis=1)
P['precision'] = (P[T] / P['n']).round(3)
P['precision_excl_uncertain'] = (P[T] / (P[T] + P[F])).round(3)
P['population_flags'] = P.stratum.map(pop.stratum.value_counts())
P['class'] = P.stratum.str.split(':').str[1]
P = P[['check', 'class', 'n', T, F, U, 'precision', 'precision_excl_uncertain', 'population_flags']]
P.columns = ['check', 'class', 'n_sampled', 'true', 'false', 'uncertain', 'precision', 'precision_excl_uncertain', 'population_flags']
P.to_csv('precision.csv', index=False); print(P.to_string(index=False)); print(V.verdict.value_counts())
