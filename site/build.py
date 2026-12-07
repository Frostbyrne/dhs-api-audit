#!/usr/bin/env python3
import csv, json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = lambda i, s, b="background": f"https://api.dhsprogram.com/rest/dhs/data?indicatorIds={i}&surveyIds={s}&breakdown={b}&f=html"
cards = [
 dict(sev="HIGH", title="Urban/rural rows built from part of the sample (older surveys)",
  what="In 49 surveys, residence subgroup denominators cover only part of the national sample, mostly in child nutrition, maternal anthropometry and breastfeeding. Tanzania 1992 adult women's short stature: urban/rural N 256/698 vs total 5,238. Ghana 1993: the missing 374 children are exactly the three northern regions. Vietnam 1997 'ever breastfed': urban 0.0, rural 0.0, total 98.6 (report: 94.3/98.3).",
  extent="895 flags · 49 surveys · report: VN1997 FR104 Table 9.1; GH1993 FR59 Table 9.5; TZ1996 FR83 Table 9.1", url=U("CN_BRFI_C_EVR","VN1997DHS")),
 dict(sev="HIGH", title="Men's response rates of 100% computed on the wrong base",
  what="Men's interview response rates by residence are 100/100 in 33 surveys whose total is below 99. Maldives 2016 shows 100/100 against a total of 68.5; the final report gives 51.1/72.7. The subgroup rows divide by men interviewed instead of men eligible.",
  extent="33 surveys · SV_RESI · report: MV2016 FR349 Table 1.1; PG2017 FR364 Table 1.1", url=U("SV_RESI_M_INT","MV2016DHS")),
 dict(sev="HIGH", title="One indicator ID carries two different indicators",
  what="Catalogue IDs such as RH_ANCS_* (antenatal care content 'of women with ANC' vs 'of all women'), CH_DIFP_C_FAL, WS_HNDW_* and CN_FDBF_C_UNW are reused for two definitions, both marked preferred. The same cell then has two values: Colombia 2010 blood pressure measured is 99.5 and 96.5. The API documentation says each indicator 'will always have a unique ID'.",
  extent="1,669 survey × indicator pairs · 215 surveys · ≈129k cells under more than one DataId", url=U("RH_ANCS_W_BLP","CO2010DHS")),
 dict(sev="HIGH", title="Ever-married samples: some subgroup rows not adjusted to all women",
  what="Pakistan 1991 teens pregnant with first child, by education: 14.5/11.3/13.6 (report: 5.0/2.1/2.1). Nepal 2001 teen childbearing by wealth: 46–59% against a total of 21.4 (report: every subgroup 8–41%).",
  extent="up to 266 flags · 38 surveys · report: PK1991 FR29 Table 4.13; NP2001 FR132 Table 4.10", url=U("FE_TNPG_W_PRG","PK1991DHS")),
 dict(sev="HIGH", title="Numerator from a sub-population divided by everyone",
  what="Kenya 2014 smoking in the home: daily 5.8 / never 40.5. The question was asked only in full-questionnaire households; the report gives 12.1 / 85.0. Peru 2012 living arrangements: children under 15 counted over children under 18 (both parents 60.2% vs report 72.2).",
  extent="KE2014, PE2012 families · report: FR308 Table 2.3; FR284 Cuadro 1.9", url=U("HC_SMKH_H_DLY","KE2014DHS")),
 dict(sev="HIGH", title="“Knowledge of a method” above 100%: components summed instead of combined",
  what="Philippines 2008: 110.3%, which equals the sum (110.2) of the five component methods in the report. Rwanda 2008: 119.1%, while no method in the report exceeds 99.5. Burkina Faso 2021 knowledge of injections: 159.1%. The same construction presumably inflates cells that stay below 100, which can't be detected.",
  extent="13 cells · 5 surveys (above 100) · report: PH2008 FR224 Table 5.1; RW2008 FR215 Table 5.1", url=U("FP_KMTM_W_INJ","BF2021DHS","national")),
 dict(sev="HIGH", title="Single-survey construction errors",
  what="Dominican Republic 1996: 'ORT or increased fluids' equals 'ORT' in every cell (13.8; the report implies 58.3). India 1993: women with no antenatal care (48.3%) are counted again as 'provider missing', so the distribution totals about 148%. Ethiopia 2000: the majority 'No education' group is dropped, so 'No education or primary' equals 'Primary'.",
  extent="DR1996, IA1993, ET2000 · report: FR82 Cuadro 8.15; FR118 pp176–177", url=U("CH_DIAT_C_ORI","DR1996DHS")),
 dict(sev="MEDIUM", title="Denominators taken from the wrong base",
  what="Cooking-place indicators carry population counts as denominators: Nigeria 2024 gives 181,397 where the report has 40,047 households. Girls' FGM indicators share one denominator that isn't the number of girls (Senegal 2017: 1,956 vs 14,008). The percentages are right, but anyone pooling or re-weighting with the published Ns gets wrong results.",
  extent="151 pairs in 22 surveys (HC_CKPL); 33 of 35 surveys (FG_PFCG) · report: NG2024 FR395 Table 2.2; SN2017 FR345 Table 17.5", url=U("HC_CKPL_H_HSE","NG2024DHS")),
 dict(sev="MEDIUM", title="Violence indicators: misaligned unweighted denominators",
  what="In DV_FMVL, the 15–19 age row's unweighted N equals the 20–29 row's (DR Congo 2023: 3,708 vs the correct 1,868; the 15–17 + 18–19 rows give the right figure).",
  extent="648 cells · 132 surveys", url=U("DV_FMVL_W_PAS","CD2023DHS")),
 dict(sev="MEDIUM", title="Contraceptive use: 'any method' recalculated, 'not using' left unchanged",
  what="Among married women, 'any method' + 'not using' sums to under 100 by up to 0.9 points. Jordan 2007 urban: the API has 57.8 + 41.9 = 99.7, the report 58.1 + 41.9. Honduras 2011 El Paraíso: the API has 77.0 + 22.7, the report 77.3 + 22.7. 'Any method' was recalculated and the complement was not.",
  extent="43 cells · 7 surveys · report: JO2007 FR209 Table 5.4; HN2011 FR274 Cuadro 7.3", url=U("FP_CUSM_W_ANY,FP_CUSM_W_NCU","JO2007DHS")),
 dict(sev="MEDIUM", title="Impossible derived statistics published instead of suppressed",
  what="Postneonatal mortality 'relative error' is negative in 17 cells (down to −99.5), each where the rate is 0. DR Congo 2023 mean men's interview duration is −8 minutes.",
  extent="≈18 cells", url=U("SV_INTV_M_MNI","CD2023DHS","national")),
]
prec=[dict(check=r["check"],cls=r["class"],flags=r["population_flags"],n=r["n_sampled"],prec=f'{float(r["precision"]):.2f}') for r in csv.DictReader(open(os.path.join(R,"verify/precision.csv")))]
h=open(os.path.join(R,"site/template.html")).read().replace("/*__CARDS__*/[]",json.dumps(cards)).replace("/*__PREC__*/[]",json.dumps(prec))
h=h.replace('const SEV={HIGH:"var(--critical)",MEDIUM:"var(--serious)","DATA LOSS":"var(--warning)"};','const SEV={HIGH:"var(--critical)",MEDIUM:"var(--serious)"};')
open(os.path.join(R,"docs/index.html"),"w").write(h); open(os.path.join(R,"docs/.nojekyll"),"w").write("")
json.dump(cards,open(os.path.join(R,"docs/root_causes.json"),"w"),indent=1); print("built",len(cards))
