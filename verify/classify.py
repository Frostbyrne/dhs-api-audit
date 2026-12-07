"""Assign each final ERROR/LIKELY ERROR flag (and ANOMALY D/X flags) a root-cause / false-positive family.
Rules were derived from hand verification (see CONFIRMED.md); unresolved flags get 'UNRESOLVED'."""
import re, pandas as pd, numpy as np, pyarrow.parquet as pq

F = pd.read_parquet('../out/flags.parquet'); F['flag_idx'] = F.index
SV = pd.read_csv('../data/surveys.csv').set_index('SurveyId')
IND = pd.read_csv('../data/indicators.csv').drop_duplicates('IndicatorId').set_index('IndicatorId')
fin = F.class_final.isin(['ERROR', 'LIKELY ERROR'])

# Total rows (national + background "Total ..." rows) for B-check pairs
B = F[fin & F.check.isin(['B1', 'B1w', 'B2', 'B3'])]
T = pq.read_table('../data/dhs.parquet', columns=['SurveyId', 'IndicatorId', 'CharacteristicCategory', 'CharacteristicLabel',
                  'Value', 'DenominatorWeighted', 'DenominatorUnweighted', 'IsPreferred'],
                  filters=[('IndicatorId', 'in', list(B.indicator.unique())), ('CharacteristicCategory', 'in',
                  ['Total', 'Total 15-49', 'Total 20-49', 'Total 25-49', 'Total 15-59', 'Total 15-64', 'Total 15-54',
                   'Total 18-49', 'Total 15-24', "Mother's interview status"])]).to_pandas()
T = T[T.IsPreferred == 1]
TOT = {}
for (s, i), g in T.groupby(['SurveyId', 'IndicatorId']):
    TOT[(s, i)] = g

def num(rx, s):
    m = re.search(rx, s); return float(m.group(1)) if m else np.nan

def b_rule(r):
    ev, vals, ind, sv = r.evidence, r['values'], r.indicator, r.survey
    part = ev.split('partition ')[1].split(' ')[0]
    pct = num(r'\(([+-][\d.]+)%\)', ev)
    em = 'Ever' in str(SV.UniverseOfWomen.get(sv))
    mxm = SV.MaxAgeMen.get(sv); mxw = SV.MaxAgeWomen.get(sv)
    typ = IND.IndicatorType.get(ind)
    sumN = num(r'sum\(N[uw]_i\)=([\d.]+)', vals); w = 'Nw' in vals
    sumNw = num(r'sumNw=([\d.]+)', ev); totNw = num(r'TotNw=([\d.]+)', ev)
    g = TOT.get((sv, ind))
    col = 'DenominatorWeighted' if w else 'DenominatorUnweighted'
    # FP: count indicators -- DenominatorWeighted is not a denominator
    if r.check == 'B1w' and typ in ('U', 'D', 'N'):
        return 'FP_count_indicator'
    # FP: an alternative published Total row matches the subgroup sum (15-49 / age-range comparator)
    if g is not None and not np.isnan(sumN):
        alt = g[(g.CharacteristicCategory != "Mother's interview status")][col].dropna()
        if any(abs(a - sumN) <= max(2, 0.01 * a) for a in alt):
            return 'FP_alt_total_row'
    if ind.startswith('HA_CHVT') and (mxm or 0) > 49:
        return 'FP_15_49_comparator'
    if ind.startswith('DV_FMVL') and part == 'age5_1549':
        return 'RC09_dv_age_unweighted_N_misaligned'
    if part.startswith('age') and g is not None and g.CharacteristicCategory.isin(['Total 20-49', 'Total 25-49', 'Total 18-49', 'Total 15-24']).any():
        return 'FP_age_restricted_total'
    if ind.startswith('SV_RESI') and (re.search(r'range=\[(100,100|0,0)\]', ev + vals) or re.search(r'parts=(100|0)\.000', ev + vals) or (not np.isnan(pct) and pct < -1)):
        return 'RC08_sample_implementation_subgroups'
    if sv == 'PK2006DHS' and part == 'wealth5':
        return 'FP_design_wealth_subsample'
    if sv == 'ET2000DHS' and part.startswith('edu'):
        return 'RC13_ET2000_no_education_dropped'
    if ind.startswith(('HC_CKPL_H', 'HC_CKTC_H', 'HC_CKFL_H')) and r.check == 'B3':
        return 'RC07_wrong_denominator_attached'
    if ind.startswith('FG_PFCG_C_GC'):
        return 'RC07_wrong_denominator_attached'
    # child-level education: children of non-interviewed mothers
    if part.startswith('edu') and ind[8] == 'C' and g is not None:
        mi = g[(g.CharacteristicCategory == "Mother's interview status") & (g.CharacteristicLabel == 'Interviewed')][col]
        if len(mi) and not np.isnan(sumN) and abs(mi.iloc[0] - sumN) <= max(3, 0.02 * mi.iloc[0]):
            return 'FP_mother_not_interviewed'
        if not len(mi) and pct < 0 and pct >= -40:
            return 'FP_mother_not_interviewed_likely'
    if em and part in ('ceb5', 'maternity3'):
        return 'FP_EM_interview_subpopulation'
    if em and not np.isnan(pct) and abs(pct) <= 25:
        return 'FP_EM_all_women_factor_Ns'
    if em and ind.startswith(('FE_TNPG', 'FE_FRTY', 'FE_')) and (np.isnan(pct) or abs(pct) > 25):
        return 'RC06_EM_unadjusted_subgroups'
    if part == 'residence' and int(SV.SurveyYear.get(sv, 2100)) < 2005:
        return 'RC05_old_survey_residence_rows'
    if r.check == 'B3' and not np.isnan(sumNw) and not np.isnan(totNw) and totNw > 0:
        diff = num(r'\|diff\|=([\d.]+)', ev); share = max(0, (totNw - sumNw) / totNw)
        rng = 100 if 'MeasurementType' else 100
        if share * 100 >= diff:
            return 'FP_missing_group_can_explain'
    if r.check == 'B2' and 'outside subgroup range by' in ev:
        by = num(r'range by ([\d.]+)', ev)
        if by <= 0.3:
            return 'FP_rounding_or_missing_small'
    return 'UNRESOLVED_B'

def rule(r):
    c, ind, sv = r.check, r.indicator, r.survey
    if c == 'A2':
        if ind == 'CM_ECMR_C_PNX': return 'RC02_undefined_relative_error_negative'
        if ind.startswith('DV_PPSV'): return 'RC12b_catalogue_measurementtype'
        if ind.startswith('FP_KMT'): return 'RC01_knowledge_composite_sum_over_100'
        if ind == 'RH_ANCP_W_TOT': return 'RC04_IA1993_noANC_counted_as_missing'
        if ind.startswith('SV_INTV'): return 'RC14_negative_interview_duration'
    if c in ('B1', 'B1w', 'B2', 'B3'): return b_rule(r)
    if c == 'C1':
        s = num(r'sum=([\d.]+)', r['values'])
        if ind.startswith('HC_CHAR_') and 'smoking' in ind and sv == 'KE2014DHS': return 'RC10_denominator_wider_than_numerator'
        if ind.startswith('HC_LVAR') and sv == 'PE2012DHS': return 'RC10_denominator_wider_than_numerator'
        if ind.startswith('HC_HTTC'): return 'FP_family_includes_subtotal'
        if ind.startswith('ED_EDUC') and sv == 'MR2000DHS': return 'FP_country_category_unmapped'
        if ind.startswith('FP_DMKP'): return 'FP_family_member_choice'
        if ind.startswith('FI_OCFI'): return 'FP_family_not_distribution'
        if 'Cooking fuel' in ind and sv.startswith('NG20'): return 'FP_family_incomplete_DHS8_categories'
        if s >= 90: return 'FP_unpublished_missing_category'
        return 'UNRESOLVED_C1'
    if c == 'C2': return 'RC11_DR1996_ORT_or_fluids_equals_ORT'
    if c == 'C3': return 'RC15_partial_recalculation_any_vs_notusing'
    if c in ('X1', 'X2'): return 'RC12_indicatorid_collision' if r.class_final == 'ERROR' else 'FP_identical_duplicate'
    return 'OTHER'

if __name__ == '__main__':
    E = F[fin].copy()
    E['family'] = E.apply(rule, axis=1)
    E.to_parquet('classified.parquet')
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
    print(E.groupby(['check', 'family']).agg(flags=('survey', 'size'), surveys=('survey', 'nunique'),
          indicators=('indicator', 'nunique')).to_string())
