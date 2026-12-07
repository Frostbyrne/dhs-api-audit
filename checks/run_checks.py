#!/usr/bin/env python3
"""DHS STATcompiler API audit -- implements the pre-registered checks in CHECKS.md.

    python checks/run_checks.py [--data data/dhs.parquet] [--recheck N]

Outputs: out/flags.parquet, out/flags_summary.csv, out/top_examples.md,
         checks/distribution_families.csv (C1 family detection, generated).

Conventions
- Display unit u = 10**(-Precision) ("1 unit in the last displayed digit").
- Every flag carries `class` (pre-registered class) and `class_final` (after the
  documented-caveat annotation in `posthoc_note`). Reclassification is never silent:
  class_final != class only when posthoc_note names the DHS convention used.
- `posthoc_check` = True marks checks/operationalisations that were NOT pre-registered.
"""
import argparse, json, os, random, sys, time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHK = os.path.join(ROOT, "checks")
OUT = os.path.join(ROOT, "out")
API = "https://api.dhsprogram.com/rest/dhs/data"

FLAG_COLS = ["check", "class", "class_final", "posthoc_check", "ids", "survey", "indicator",
             "characteristic", "values", "evidence", "magnitude", "posthoc_note"]

STR_COLS = ["IndicatorId", "IndicatorType", "SurveyId", "CharacteristicCategory",
            "CharacteristicLabel", "MeasurementType", "DHS_CountryCode", "CountryName",
            "Indicator", "Breakdown"]


# ----------------------------------------------------------------------------- utils
def unit(prec):
    p = pd.to_numeric(prec, errors="coerce").fillna(1).clip(0, 6)
    return np.power(10.0, -p.astype(float))


def fmt(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "NA"
    return f"{x:.6g}"


def mkflags(df, **cols):
    """Build a flag frame from a data frame + column expressions/constants."""
    out = pd.DataFrame(index=df.index)
    for c in FLAG_COLS:
        v = cols.get(c, "")
        out[c] = v
    out["class_final"] = cols.get("class_final", out["class"])
    out["posthoc_check"] = bool(cols.get("posthoc_check", False))
    return out.reset_index(drop=True)


def empty_flags():
    return pd.DataFrame({c: pd.Series(dtype="object") for c in FLAG_COLS})


def char_str(cat, lab):
    return cat.astype(str) + ": " + lab.astype(str)


def prep(df):
    """Normalise column types; add u (display unit). Works on real or synthetic frames."""
    df = df.copy()
    for c in ["Value", "CILow", "CIHigh", "DenominatorWeighted", "DenominatorUnweighted"]:
        if c not in df:
            df[c] = np.nan
        df[c] = pd.to_numeric(df[c], errors="coerce").astype(float)
    for c, d in [("Precision", 1), ("IsTotal", 0), ("ByVariableId", 0), ("IsPreferred", 1)]:
        if c not in df:
            df[c] = d
    df["ByVariableId"] = pd.to_numeric(df["ByVariableId"], errors="coerce").fillna(0).astype(int)
    df["IsTotal"] = pd.to_numeric(df["IsTotal"], errors="coerce").fillna(0).astype(int)
    if "DataId" not in df:
        df["DataId"] = np.arange(len(df))
    df["u"] = unit(df["Precision"])
    for c in ["CharacteristicCategory", "CharacteristicLabel"]:
        if c in df:
            df[c] = df[c].astype(str).str.strip()
    return df


# ----------------------------------------------------------------------------- A
def check_A1(df):
    """CI_Low > CI_High, or value outside [CI_Low, CI_High] (tolerance: 1 display unit)."""
    d = df[df.CILow.notna() & df.CIHigh.notna() & df.Value.notna()]
    bad_order = d.CILow > d.CIHigh + d.u
    outside = (d.Value < d.CILow - d.u) | (d.Value > d.CIHigh + d.u)
    d = d[bad_order | outside]
    if not len(d):
        return empty_flags()
    mag = np.maximum.reduce([d.CILow - d.CIHigh, d.CILow - d.Value, d.Value - d.CIHigh]) / d.u
    return mkflags(d, check="A1", **{"class": "ERROR"}, ids=d.DataId.astype(str), survey=d.SurveyId,
                   indicator=d.IndicatorId,
                   characteristic=char_str(d.CharacteristicCategory, d.CharacteristicLabel),
                   values="value=" + d.Value.map(fmt).astype(object) + " CI=[" + d.CILow.map(fmt).astype(object) + "," + d.CIHigh.map(fmt).astype(object) + "]",
                   evidence=np.where(d.CILow > d.CIHigh + d.u, "CILow > CIHigh", "value outside CI"),
                   magnitude=mag)


def check_A1x(df, ind):
    """POST-HOC: CI-bound indicators (IndicatorType 'C', e.g. '... CI lower bound (-2SE)').
    The CILow/CIHigh fields are (almost) never populated in the API, so the CI bounds are
    paired with their base indicator by label and checked the same way as A1."""
    c = ind[ind.IndicatorType == "C"][["IndicatorId", "Label"]]
    lab2id = ind[ind.IndicatorType == "I"].drop_duplicates("Label").set_index("Label").IndicatorId
    pairs = []
    for _, r in c.iterrows():
        L = r.Label
        low = "lower" in L.lower()
        base = L
        for pat in [" CI lower bound", " CI upper bound", " - CI lower bound", " - CI upper bound"]:
            if pat in base:
                base = base.split(pat)[0]
        base = base.rstrip(" -")
        if base in lab2id.index:
            pairs.append((lab2id[base], r.IndicatorId, "low" if low else "high"))
    if not pairs:
        return empty_flags(), pd.DataFrame(columns=["base", "bound", "side"])
    P = pd.DataFrame(pairs, columns=["base", "bound", "side"])
    key = ["SurveyId", "CharacteristicCategory", "CharacteristicLabel", "ByVariableId"]
    base = df[df.IndicatorId.isin(P.base)][key + ["IndicatorId", "Value", "u", "DataId"]]
    out = []
    for side in ("low", "high"):
        m = P[P.side == side]
        b = df[df.IndicatorId.isin(m.bound)][key + ["IndicatorId", "Value", "DataId", "u"]]
        b = b.merge(m.rename(columns={"bound": "IndicatorId"}), on="IndicatorId")
        b = b.rename(columns={"Value": side, "DataId": side + "_id", "IndicatorId": side + "_ind", "u": side + "_u"})
        out.append(b.drop(columns="side"))
    j = base.merge(out[0], left_on=key + ["IndicatorId"], right_on=key + ["base"], how="inner").drop(columns="base")
    j = j.merge(out[1], left_on=key + ["IndicatorId"], right_on=key + ["base"], how="inner").drop(columns="base")
    j = j[j.Value.notna() & j.low.notna() & j.high.notna()]
    tol = np.maximum(j.u, np.maximum(j.low_u, j.high_u))
    bad = (j.low > j.high + tol) | (j.Value < j.low - tol) | (j.Value > j.high + tol)
    d = j[bad]
    if not len(d):
        return empty_flags(), P
    mag = np.maximum.reduce([d.low - d.high, d.low - d.Value, d.Value - d.high]) / tol[bad]
    f = mkflags(d, check="A1x", **{"class": "ERROR"}, posthoc_check=True,
                ids=d.DataId.astype(str) + "," + d.low_id.astype(str) + "," + d.high_id.astype(str),
                survey=d.SurveyId, indicator=d.IndicatorId,
                characteristic=char_str(d.CharacteristicCategory, d.CharacteristicLabel),
                values="value=" + d.Value.map(fmt).astype(object) + " CI=[" + d.low.map(fmt).astype(object) + "," + d.high.map(fmt).astype(object) + "] from " + d.low_ind + "/" + d.high_ind,
                evidence=np.where(d.low > d.high + tol[bad], "CI lower bound indicator > upper bound indicator",
                                  "value outside CI-bound indicators"),
                magnitude=mag)
    return f, P


def check_A2(df):
    """Percent outside [0,100]; Rate/Number/Mean/Median < 0. Rounding cannot move a value
    that is truly inside these bounds outside them, so no tolerance is added; exceedances
    of <= 1 display unit are flagged but noted."""
    pct = (df.MeasurementType == "Percent") & ((df.Value < 0) | (df.Value > 100))
    neg = df.MeasurementType.isin(["Rate", "Number", "Mean", "Median"]) & (df.Value < 0)
    d = df[pct | neg].copy()
    if not len(d):
        return empty_flags()
    exc = np.where(d.Value < 0, -d.Value, d.Value - 100)
    note = np.where(exc <= d.u, "exceedance <= 1 display unit", "")
    lab = d.get("Indicator", pd.Series("", index=d.index)).astype(str).str.lower()
    note = np.where(lab.str.contains("ratio|index|change"), np.char.add(note.astype(str), "; label suggests a ratio/index (may legitimately exceed 100)"), note)
    return mkflags(d, check="A2", **{"class": "ERROR"}, ids=d.DataId.astype(str), survey=d.SurveyId,
                   indicator=d.IndicatorId,
                   characteristic=char_str(d.CharacteristicCategory, d.CharacteristicLabel),
                   values="value=" + d.Value.map(fmt).astype(object) + " (" + d.MeasurementType.astype(str) + ")",
                   evidence=np.where(d.MeasurementType == "Percent", "percent outside [0,100]", "negative " + d.MeasurementType.astype(str)),
                   magnitude=exc / d.u, posthoc_note=note)


def check_A3(df):
    w = df.DenominatorWeighted < 0
    uu = df.DenominatorUnweighted < 0
    ni = df.DenominatorUnweighted.notna() & (np.abs(df.DenominatorUnweighted - np.round(df.DenominatorUnweighted)) > 1e-9)
    d = df[w | uu | ni]
    if not len(d):
        return empty_flags()
    ev = np.where(d.DenominatorUnweighted < 0, "unweighted N < 0",
                  np.where(d.DenominatorWeighted < 0, "weighted N < 0", "unweighted N not an integer"))
    return mkflags(d, check="A3", **{"class": "ERROR"}, ids=d.DataId.astype(str), survey=d.SurveyId,
                   indicator=d.IndicatorId,
                   characteristic=char_str(d.CharacteristicCategory, d.CharacteristicLabel),
                   values="Nw=" + d.DenominatorWeighted.map(fmt).astype(object) + " Nu=" + d.DenominatorUnweighted.map(fmt).astype(object),
                   evidence=ev, magnitude=1.0)


def check_A4(df):
    d = df[(df.MeasurementType == "Percent") & (df.DenominatorUnweighted == 0) & df.Value.notna()]
    if not len(d):
        return empty_flags()
    return mkflags(d, check="A4", **{"class": "ERROR"}, ids=d.DataId.astype(str), survey=d.SurveyId,
                   indicator=d.IndicatorId,
                   characteristic=char_str(d.CharacteristicCategory, d.CharacteristicLabel),
                   values="value=" + d.Value.map(fmt).astype(object) + " Nu=0 Nw=" + d.DenominatorWeighted.map(fmt).astype(object),
                   evidence="percent published with unweighted N = 0", magnitude=d.Value.abs() + 1)


# ----------------------------------------------------------------------------- B
def load_partitions(path=os.path.join(CHK, "partitions.csv")):
    p = pd.read_csv(path, dtype=str, keep_default_na=False)
    p["req"] = p.labels.str.split("|").map(lambda x: [s.strip() for s in x if s.strip()])
    if "shortfall_caveat" not in p:
        p["shortfall_caveat"] = ""
    p["opt"] = p.optional_labels.str.split("|").map(lambda x: [s.strip() for s in x if s.strip()])
    return p


def partition_groups(df, parts):
    """Return (G, R): G has one row per (SurveyId, IndicatorId, ByVariableId, partition_id)
    where the published label set is exactly a known partition: all required labels
    present, any subset of optional labels, nothing else (no duplicates). R holds the
    matched rows with a group number `gid` (for evidence ids and rounding slack)."""
    key = ["SurveyId", "IndicatorId", "ByVariableId"]
    res, rows, off = [], [], 0
    for _, p in parts.iterrows():
        sub = df[(df.CharacteristicCategory == p.category) & (df.IsTotal == 0)]
        if not len(sub):
            continue
        labs = p.req + p.opt
        idx = {l: i for i, l in enumerate(labs)}
        li = sub.CharacteristicLabel.astype(str).map(idx).astype(float)
        s = pd.DataFrame({"SurveyId": sub.SurveyId.astype(str).values, "IndicatorId": sub.IndicatorId.astype(str).values,
                          "ByVariableId": sub.ByVariableId.values, "Value": sub.Value.values,
                          "Nu": sub.DenominatorUnweighted.values, "Nw": sub.DenominatorWeighted.values,
                          "u": sub.u.values, "DataId": sub.DataId.values,
                          "li": li.values})
        s["_req"] = (s.li < len(p.req)).astype(int)
        s["_extra"] = s.li.isna().astype(int)
        s["_vnull"] = s.Value.isna().astype(int)
        s["_unull"] = s.Nu.isna().astype(int)
        s["_wnull"] = s.Nw.isna().astype(int)
        s["_vw"] = s.Value * s.Nw
        s["gid"] = s.groupby(key, sort=False).ngroup() + off
        g = s.groupby("gid", sort=False)
        a = g.agg(SurveyId=("SurveyId", "first"), IndicatorId=("IndicatorId", "first"),
                  ByVariableId=("ByVariableId", "first"), n=("li", "size"), nlab=("li", "nunique"),
                  nreq=("_req", "sum"), extra=("_extra", "sum"), vmin=("Value", "min"), vmax=("Value", "max"),
                  vnull=("_vnull", "sum"), du=("Nu", "sum"), du_null=("_unull", "sum"), dw=("Nw", "sum"),
                  dw_null=("_wnull", "sum"), vw=("_vw", "sum"), umax=("u", "max"), vsum=("Value", "sum")).reset_index()
        ok = (a.extra == 0) & (a.nreq == len(p.req)) & (a.n == a.nlab)
        a = a[ok].copy()
        a["partition_id"] = p.partition_id
        a["category"] = p.category
        a["opt_present"] = a.n - len(p.req)
        res.append(a)
        rows.append(s[s.gid.isin(a.gid)][["gid", "Value", "Nw", "Nu", "li", "DataId"]])
        off = int(s.gid.max()) + 1
    if not res:
        return pd.DataFrame(), pd.DataFrame()
    return pd.concat(res, ignore_index=True), pd.concat(rows, ignore_index=True)


def totals(df):
    """Comparator Total per (survey, indicator, by-variable). The 15-49 standard (CHECKS.md
    caveat): where the API publishes a 'Total 15-49' row next to an all-ages Total (men
    15-59/64, some women 15-64 surveys), the background subgroups refer to ages 15-49, so
    'Total 15-49' is used as the comparator (T_src records which)."""
    cols = ["SurveyId", "IndicatorId", "ByVariableId", "Value", "DenominatorWeighted",
            "DenominatorUnweighted", "u", "DataId", "MeasurementType"]
    ren = {"Value": "T", "DenominatorWeighted": "Tw", "DenominatorUnweighted": "Tu", "u": "Tu_unit", "DataId": "Tid"}
    k = ["SurveyId", "IndicatorId", "ByVariableId"]
    t = df[df.IsTotal == 1].drop_duplicates(k)[cols].rename(columns=ren)
    t["T_src"] = "Total"
    t49 = df[(df.IsTotal == 0) & (df.CharacteristicCategory == "Total 15-49")].drop_duplicates(k)[cols].rename(columns=ren)
    t49["T_src"] = "Total 15-49"
    t = pd.concat([t49, t[~t.set_index(k).index.isin(t49.set_index(k).index)]], ignore_index=True)
    return t


MISSING_MAX_SHORTFALL = 0.05  # post-hoc: a 'missing' group is small; larger shortfalls are not explained


SURVEY_AGE = {}  # SurveyId -> (MaxAgeWomen, MaxAgeMen), filled in main() from data/surveys.csv
CHILD_MISSING_MAX_SHORTFALL = 0.25  # post-hoc: mother's education is missing for children of non-interviewed mothers


def age_range_match(bad, R, parts):
    """POST-HOC, data-verified: for age partitions, find a contiguous run of age groups whose
    unweighted Ns sum to the Total N (within 1%). Returns a Series of 'a-b' labels or ''."""
    out = pd.Series("", index=bad.index, dtype=object)
    labs = parts.set_index("partition_id").req
    rr = R[R.gid.isin(bad.gid)]
    by = {g: x for g, x in rr.groupby("gid")}
    for i, r in bad.iterrows():
        if parts.set_index("partition_id").shortfall_caveat.get(r.partition_id) != "age_range" or not np.isfinite(r.Tu) or r.gid not in by:
            continue
        x = by[r.gid].dropna(subset=["Nu"]).sort_values("li")
        L, N = x.li.astype(int).tolist(), x.Nu.tolist()
        lab = labs[r.partition_id]
        for a in range(len(N)):
            for b in range(a, len(N)):
                if (a, b) == (0, len(N) - 1):
                    continue
                if abs(sum(N[a:b + 1]) - r.Tu) <= max(2, 0.01 * r.Tu):
                    out[i] = lab[L[a]].split("-")[0] + "-" + lab[L[b]].split("-")[-1]
                    break
            if out[i]:
                break
    return out


def b_caveat(bad, parts, R=None):
    """Annotation for B flags from the subgroup-N shortfall relative to the Total N.
    Returns (note, reclassify).
    Reclassified by documented CHECKS.md caveats ('CAVEAT:'):
      - 'missing' group in the Total: education partitions, shortfall <= 5% (child-level
        indicators: <= 25%, since mother's education is missing for children whose mother was not
        interviewed -- threshold post-hoc);
      - 15-49 standard: age partitions, or a men's/women's indicator in a survey whose eligible
        age range extends beyond 49 (data/surveys.csv MaxAgeMen/MaxAgeWomen).
    Reclassified by a post-hoc, data-verified convention ('POST-HOC CONVENTION:'):
      - age partitions where a contiguous run of age groups sums exactly to the Total N
        (the Total is defined for a narrower age range, e.g. 20-49 or 25-49)."""
    cav = bad.partition_id.map(parts.set_index("partition_id").shortfall_caveat).fillna("")
    useu = bad.Tu.notna() & (bad.du_null == 0) & (bad.Tu > 0)
    short = np.where(useu, (bad.Tu - bad.du) / bad.Tu.where(bad.Tu > 0),
                     (bad.Tw - bad.dw) / bad.Tw.where(bad.Tw > 0))
    short = pd.Series(short, index=bad.index).astype(float)
    pct = (100 * short).map(lambda x: f"{x:.1f}%" if np.isfinite(x) else "NA").astype(object)
    level = bad.IndicatorId.astype(str).str.split("_").str[2].fillna("")
    agew = bad.SurveyId.map(lambda x: SURVEY_AGE.get(x, (49, 49))[0])
    agem = bad.SurveyId.map(lambda x: SURVEY_AGE.get(x, (49, 49))[1])
    wide = ((level == "M") & (agem > 49)) | ((level == "W") & (agew > 49))
    note = pd.Series("", index=bad.index, dtype=object)
    re = pd.Series(False, index=bad.index)
    thr = np.where(level == "C", CHILD_MISSING_MAX_SHORTFALL, MISSING_MAX_SHORTFALL)
    m_miss = (cav == "missing") & (short > 0.01) & (short <= thr)
    m_age = (cav == "age_range") & (short > 0.01)
    m_big = (cav == "missing") & (short > thr)
    m_sub = (cav == "interview_subpop") & (short > 0.01)
    m_none = (cav == "") & (short > 0.01)
    m_over = short < -0.01
    m_wide = wide & (short > 0.01) & ~m_miss & ~m_age
    note[m_miss] = "CAVEAT: Total can include a 'missing'/'don't know' group not published as a subgroup (CHECKS.md); subgroup N shortfall " + pct[m_miss]
    note[m_age] = "CAVEAT: 15-49 standard -- the survey Total can cover ages outside the 15-49 groups (CHECKS.md); subgroup N shortfall " + pct[m_age]
    note[m_big] = "subgroup N shortfall " + pct[m_big] + " is too large for a 'missing' group; not reclassified"
    note[m_none] = "subgroup Ns cover only " + (100 - 100 * short[m_none]).map(lambda x: f"{x:.1f}%").astype(object) + " of the Total N, but this partition cannot have unpublished groups; no documented convention applies"
    note[m_sub] = "POST-HOC explanation (not a CHECKS.md caveat, not reclassified): this characteristic comes from the individual interview; in ever-married-sample surveys the biomarker/household Total also covers non-interviewed (never-married) women. Subgroup N shortfall " + pct[m_sub]
    note[m_over] = "subgroup Ns EXCEED the Total N by " + (-100 * short[m_over]).map(lambda x: f"{x:.1f}%").astype(object)
    note[m_wide] = "CAVEAT: 15-49 standard -- survey eligible ages extend beyond 49 and subgroups refer to 15-49 (CHECKS.md); subgroup N shortfall " + pct[m_wide]
    re[m_miss | m_age | m_wide] = True
    if R is not None and "Nu" in R and (cav == "age_range").any():
        rng = age_range_match(bad[cav == "age_range"], R, parts).reindex(bad.index).fillna("")
        m_rng = rng != ""
        note[m_rng] = "POST-HOC CONVENTION (data-verified): the Total N equals the sum of age groups " + rng[m_rng] + "; the Total is defined for that age range only"
        re[m_rng] = True
    return note.values, re.values


def check_B(df, parts):
    G, R = partition_groups(df, parts)
    if not len(G):
        return empty_flags(), empty_flags(), empty_flags(), empty_flags(), {}
    T = totals(df)
    T["SurveyId"] = T.SurveyId.astype(str)
    T["IndicatorId"] = T.IndicatorId.astype(str)
    T["MeasurementType"] = T.MeasurementType.astype(str)
    G = G.merge(T, on=["SurveyId", "IndicatorId", "ByVariableId"], how="inner")
    def allids(bad):
        r = R[R.gid.isin(bad.gid)].groupby("gid").DataId.agg(lambda x: ",".join(map(str, x)))
        return bad.Tid.astype(str) + "," + bad.gid.map(r).astype(object).fillna("").astype(str)
    G["characteristic"] = G.category
    stats = {"B_groups_matched": int(len(G))}
    # ---- B1 unweighted N additivity
    b = G[(G.du_null == 0) & G.Tu.notna()].copy()
    stats["B1_tested"] = int(len(b))
    b["diff"] = b.du - b.Tu
    bad = b[(b["diff"].abs() > 0.01 * b.Tu) & (b["diff"].abs() > 2)].copy()
    note, re = b_caveat(bad, parts, R)
    B1 = mkflags(bad, check="B1", **{"class": "ERROR"}, ids=allids(bad), survey=bad.SurveyId, indicator=bad.IndicatorId,
                 characteristic=bad.characteristic,
                 values="sum(Nu_i)=" + bad.du.map(fmt).astype(object) + " Total Nu=" + bad.Tu.map(fmt).astype(object),
                 evidence="partition " + bad.partition_id + " vs " + bad.T_src.astype(str) + ": diff=" + bad["diff"].map(fmt).astype(object) + " (" + (100 * bad["diff"] / bad.Tu).map(lambda x: f"{x:+.1f}%").astype(object) + ")",
                 magnitude=(bad["diff"].abs() / bad.Tu.clip(lower=1)), posthoc_note=note,
                 class_final=np.where(re, "ANOMALY", "ERROR"))
    # ---- B1w (post-hoc): weighted N additivity, same thresholds
    b = G[(G.dw_null == 0) & G.Tw.notna()].copy()
    b["diff"] = b.dw - b.Tw
    tolw = np.maximum(0.01 * b.Tw, 2 + 0.5 * b.n)  # weighted Ns are rounded to integers
    bad = b[(b["diff"].abs() > tolw)].copy()
    note, re = b_caveat(bad.assign(du_null=1), parts)  # weighted shortfall
    B1w = mkflags(bad, check="B1w", **{"class": "ERROR"}, posthoc_check=True, ids=allids(bad), survey=bad.SurveyId,
                  indicator=bad.IndicatorId, characteristic=bad.characteristic,
                  values="sum(Nw_i)=" + bad.dw.map(fmt).astype(object) + " Total Nw=" + bad.Tw.map(fmt).astype(object),
                  evidence="partition " + bad.partition_id + " vs " + bad.T_src.astype(str) + ": diff=" + bad["diff"].map(fmt).astype(object) + " (" + (100 * bad["diff"] / bad.Tw.clip(lower=1)).map(lambda x: f"{x:+.1f}%").astype(object) + ")",
                  magnitude=(bad["diff"].abs() / bad.Tw.clip(lower=1)), posthoc_note=note,
                  class_final=np.where(re, "ANOMALY", "ERROR"))
    # ---- B2 weighted-mean bound (Percent, Mean)
    # scope (post-hoc clarification): B2/B3 apply to proportions and means, i.e. IndicatorType 'I'.
    # Excluded: standard errors / relative errors / CI bounds (types E, C; labelled 'Percent' in the
    # catalogue but not weighted means) and composition indicators whose subgroup values are the
    # subgroups' shares of the population (Total = 100 and parts sum to 100, e.g. 'Percentage of women').
    itype = df[["IndicatorId", "IndicatorType"]].drop_duplicates("IndicatorId")
    itype = itype.assign(IndicatorId=itype.IndicatorId.astype(str)).set_index("IndicatorId").IndicatorType.astype(str)
    G["IndicatorType"] = G.IndicatorId.map(itype)
    comp = ((G["T"] - 100).abs() <= G.Tu_unit) & ((G.vsum - 100).abs() <= G.n * 0.5 * G.umax + 0.1)
    # indicator-level: Total is 100 in every survey -> a population-composition indicator
    tt = T[T.T_src == "Total"].groupby("IndicatorId").T.agg(lambda x: bool(((x - 100).abs() < 1e-9).all()))
    comp = comp | G.IndicatorId.map(tt).fillna(False).astype(bool)
    stats["B2_excluded_composition"] = int(comp.sum())
    stats["B2_excluded_not_type_I"] = int((G.IndicatorType != "I").sum())
    G2 = G[G.MeasurementType.isin(["Percent", "Mean"]) & (G.IndicatorType == "I") & ~comp & (G.vnull == 0) & G["T"].notna()].copy()
    stats["B2_tested"] = int(len(G2))
    tol = np.maximum(G2.umax, G2.Tu_unit)
    lo = G2["T"] < G2.vmin - tol
    hi = G2["T"] > G2.vmax + tol
    bad = G2[lo | hi].copy()
    t = tol[lo | hi]
    dist = np.where(bad["T"] < bad.vmin, bad.vmin - bad["T"], bad["T"] - bad.vmax)
    note, re = b_caveat(bad, parts, R)
    B2 = mkflags(bad, check="B2", **{"class": "ERROR"}, ids=allids(bad), survey=bad.SurveyId, indicator=bad.IndicatorId,
                 characteristic=bad.characteristic,
                 values="Total=" + bad["T"].map(fmt).astype(object) + " subgroup range=[" + bad.vmin.map(fmt).astype(object) + "," + bad.vmax.map(fmt).astype(object) + "]",
                 evidence="partition " + bad.partition_id + " vs " + bad.T_src.astype(str) + ": Total outside subgroup range by " + pd.Series(dist, index=bad.index).map(fmt).astype(object),
                 magnitude=dist / t, posthoc_note=note, class_final=np.where(re, "ANOMALY", "ERROR"))
    # ---- B3 weighted-mean identity
    G3 = G2[(G2.dw_null == 0) & (G2.dw > 0) & G2.Tw.notna()].copy()
    stats["B3_tested"] = int(len(G3))
    est = G3.vw / G3.dw
    # rounding propagation: values +-u/2 (parts) + Total +-u/2 + weighted Ns +-0.5 each
    rr = R[R.gid.isin(G3.gid)].merge(pd.DataFrame({"gid": G3.gid.values, "_est": est.values}), on="gid")
    rr["_sl"] = 0.5 * (rr.Value - rr._est).abs()
    nslack = G3.gid.map(rr.groupby("gid")._sl.sum()).values / G3.dw
    tol3 = 0.5 * G3.umax + 0.5 * G3.Tu_unit + nslack + 1e-9
    diff = G3["T"] - est
    m = diff.abs() > tol3
    bad = G3[m].copy()
    est_b, diff_b, tol_b = est[m], diff[m], tol3[m]
    note, re = b_caveat(bad, parts, R)
    B3 = mkflags(bad, check="B3", **{"class": "LIKELY ERROR"}, ids=allids(bad), survey=bad.SurveyId,
                 indicator=bad.IndicatorId, characteristic=bad.characteristic,
                 values="Total=" + bad["T"].map(fmt).astype(object) + " weighted mean of parts=" + est_b.map(lambda x: f"{x:.3f}").astype(object),
                 evidence="partition " + bad.partition_id + " vs " + bad.T_src.astype(str) + ": |diff|=" + diff_b.abs().map(lambda x: f"{x:.3f}").astype(object) + " > tol " + tol_b.map(lambda x: f"{x:.3f}").astype(object) + "; sumNw=" + bad.dw.map(fmt).astype(object) + " TotNw=" + bad.Tw.map(fmt).astype(object),
                 magnitude=diff_b.abs() / tol_b, posthoc_note=note,
                 class_final=np.where(re, "ANOMALY", "LIKELY ERROR"))
    return B1, B1w, B2, B3, stats


# ----------------------------------------------------------------------------- C
SUBTOTAL_WORDS = ("any ", "total", "subtotal")


def build_families(ind):
    """Candidate percent-distribution families.

    The pre-registration says 'IndicatorType "D"', but in this API 'D' means
    *Denominator* (weighted N), not distribution. Operationalisation used (post-hoc,
    documented): an indicator belongs to a distribution family if it has a non-empty
    IndicatorTotalId pointing to an IndicatorType 'T' ('Total' = 100%) indicator; the family
    is (IndicatorTotalId, Level2) because some totals are shared by several tables (e.g. the
    household-characteristics total covers floor, wall and roof material). Members are
    IndicatorType I (categories) and S (missing / don't know categories). Labels share a
    stem (text before ':') in most families; the stem is recorded for documentation."""
    t_ids = set(ind[ind.IndicatorType == "T"].IndicatorId)
    m = ind[(ind.IndicatorTotalId.isin(t_ids)) & ind.IndicatorType.isin(["I", "S"]) &
            (ind.MeasurementType == "Percent")].copy()
    m["family"] = m.IndicatorTotalId + "|" + m.Level2
    m["stem"] = m.Label.str.split(":").str[0].str.strip()
    m["subtotal_label"] = m.Label.str.lower().map(
        lambda s: any(s.split(":")[-1].strip().startswith(w) for w in SUBTOTAL_WORDS))
    return m[["family", "IndicatorId", "IndicatorType", "Label", "stem", "subtotal_label"]]


def c_groups(df):
    k = ["SurveyId", "CharacteristicCategory", "CharacteristicLabel", "ByVariableId"]
    return k + ["CharacteristicId"] if "CharacteristicId" in df else k


DUP_KEY = ["SurveyId", "IndicatorId", "CharacteristicId", "CharacteristicCategory", "CharacteristicLabel", "ByVariableId"]


def check_X1(df):
    """POST-HOC (found while developing C1): the same cell (survey x indicator x
    characteristic x by-variable) published under >1 DataId. Identical copies -> ANOMALY
    (double counting risk for API users); conflicting values -> ERROR (a cell has one value).
    Returns (flags, deduplicated frame keeping the lowest DataId)."""
    key = [c for c in DUP_KEY if c in df]
    dmask = df.duplicated(key, keep=False)
    d = df[dmask]
    if not len(d):
        return empty_flags(), df
    d = d.sort_values("DataId")
    vv = d.Value.fillna(-9e99).astype(str) + "/" + d.DenominatorWeighted.fillna(-1).astype(str) + "/" + d.DenominatorUnweighted.fillna(-1).astype(str)
    g = d.assign(_v=vv).groupby(key, observed=True, sort=False).agg(
        n=("DataId", "size"), nv=("_v", "nunique"), ids=("DataId", lambda x: ",".join(map(str, x))),
        vals=("Value", lambda x: "/".join(fmt(v) for v in x))).reset_index()
    g = g[g.n > 1]
    g["conflict"] = g.nv > 1
    # one flag per survey x indicator x (conflicting | identical), listing the cells
    g["cell"] = char_str(g.CharacteristicCategory, g.CharacteristicLabel)
    a = g.groupby(["SurveyId", "IndicatorId", "conflict"], observed=True).agg(
        ncell=("cell", "size"), cells=("cell", lambda x: "; ".join(list(x)[:5]) + (" ..." if len(x) > 5 else "")),
        ids=("ids", lambda x: ",".join(list(x)[:10])), vals=("vals", lambda x: "; ".join(list(x)[:5]))).reset_index()
    f = mkflags(a, check="X1", **{"class": "ERROR"}, posthoc_check=True, ids=a.ids, survey=a.SurveyId.astype(str),
                indicator=a.IndicatorId.astype(str), characteristic=a.cells,
                values="values=" + a.vals, evidence=a.ncell.astype(str) + " cells published under >1 DataId; " + np.where(a.conflict, "CONFLICTING values/denominators", "identical copies"),
                magnitude=a.ncell.astype(float), class_final=np.where(a.conflict, "ERROR", "ANOMALY"))
    f["class"] = np.where(a.conflict.values, "ERROR", "ANOMALY")
    bad_pairs = a[a.conflict][["SurveyId", "IndicatorId"]].astype(str)
    df = df.sort_values("DataId").drop_duplicates(key, keep="first").sort_index()
    if len(bad_pairs):
        k = df.SurveyId.astype(str) + "|" + df.IndicatorId.astype(str)
        df = df[~k.isin(set(bad_pairs.SurveyId + "|" + bad_pairs.IndicatorId))]
    return f, df


def check_X2(ind):
    """POST-HOC: catalogue integrity -- one IndicatorId used for >1 catalogue entries with
    different labels (data rows under that id cannot be attributed to one definition)."""
    d = ind[ind.IndicatorId.duplicated(keep=False)]
    out = []
    for i, g in d.groupby("IndicatorId"):
        labs = sorted(set(g.Label))
        out.append(dict(check="X2", **{"class": "ERROR" if len(labs) > 1 else "ANOMALY"},
                        class_final="ERROR" if len(labs) > 1 else "ANOMALY", posthoc_check=True, ids="",
                        survey="(catalogue)", indicator=i, characteristic="", values=" || ".join(labs),
                        evidence=f"{len(g)} catalogue entries share this IndicatorId" + ("; labels differ" if len(labs) > 1 else "; identical labels"),
                        magnitude=float(len(labs)), posthoc_note=""))
    return pd.DataFrame(out) if out else empty_flags()



def resolve_families(df, fam, min_pass=0.8):
    """Data validation of candidate families: drop label-flagged subtotals, then greedily
    drop the member whose removal most raises the share of (survey x characteristic)
    groups summing to 100 +- tol, until >= min_pass of groups pass. Families that never
    reach min_pass are excluded from C1 (not a clean distribution)."""
    out = []
    key = c_groups(df)
    for f, g in fam.groupby("family"):
        members = list(g.IndicatorId)
        d = df[df.IndicatorId.isin(members) & df.Value.notna()][key + ["IndicatorId", "Value", "u"]]
        if not len(d):
            out.append(dict(family=f, status="no data", members="", dropped="", pass_rate=np.nan, n_groups=0))
            continue
        W = d.pivot_table(index=key, columns="IndicatorId", values="Value", aggfunc="first", observed=True)
        U = d.groupby(key, observed=True).u.max().reindex(W.index)
        dropped = [i for i in g[g.subtotal_label].IndicatorId if i in W.columns]
        cols = [c for c in W.columns if c not in dropped]

        def rate(cs):
            if not cs:
                return 0.0
            s = W[cs].sum(axis=1, min_count=1)
            n = W[cs].notna().sum(axis=1)
            tol = n * 0.5 * U + 0.1
            return float(((s - 100).abs() <= tol).mean())
        r = rate(cols)
        while r < min_pass and len(cols) > 2:
            best = max(((rate([x for x in cols if x != c]), c) for c in cols))
            if best[0] <= r:
                break
            r = best[0]
            cols.remove(best[1])
            dropped.append(best[1])
        out.append(dict(family=f, status="used" if r >= min_pass and len(cols) >= 2 else "excluded (no subset sums to 100)",
                        members="|".join(cols), dropped="|".join(dropped), pass_rate=round(r, 4), n_groups=int(len(W))))
    return pd.DataFrame(out)


C1_MISSING_MAX = 2.0


def check_C1(df, famres, fam_types=None):
    if fam_types is None:
        fam_types = pd.DataFrame(columns=["family", "IndicatorId", "IndicatorType"])
    key = c_groups(df)
    used = famres[famres.status == "used"]
    flags = []
    tested = 0
    for _, fr in used.iterrows():
        mem = fr.members.split("|")
        d = df[df.IndicatorId.isin(mem)][key + ["IndicatorId", "Value", "u", "DataId"]]
        d = d[d.Value.notna()]
        if not len(d):
            continue
        # family members available anywhere in the survey (to detect suppressed rows)
        surv_members = d.groupby("SurveyId", observed=True).IndicatorId.nunique()
        g = d.groupby(key, observed=True).agg(s=("Value", "sum"), n=("Value", "size"), umax=("u", "max"),
                                              ids=("DataId", lambda x: ",".join(map(str, x)))).reset_index()
        g["n_survey"] = g.SurveyId.map(surv_members).astype(int)
        # scope: a survey that does not publish the full member set is not an exhaustive
        # distribution there -> under-sums are out of scope (over-sums are still tested)
        g = g[(g.n_survey == len(mem)) | (g.s > 100)]
        tested += len(g)
        g["tol"] = g.n * 0.5 * g.umax + 0.1
        g["dev"] = g.s - 100
        bad = g[g.dev.abs() > g.tol].copy()
        if not len(bad):
            continue
        partial = (bad.n < bad.n_survey) & (bad.dev < 0)
        allm = (bad.n_survey < len(mem)) & (bad.dev < 0)
        # does the survey publish ANY 'missing/don't know' (type S) member of this family?
        s_ids = set(fam_types[(fam_types.family == fr.family) & (fam_types.IndicatorType == "S")].IndicatorId)
        s_surv = set(df[df.IndicatorId.isin(s_ids)].SurveyId.astype(str).unique()) if s_ids else set()
        nomiss = ~bad.SurveyId.astype(str).isin(s_surv) & (bad.dev < 0) & (bad.dev >= -C1_MISSING_MAX)
        note = pd.Series("", index=bad.index, dtype=object)
        re = pd.Series(False, index=bad.index)
        note[allm] = "survey publishes fewer family members than the family's full set (category may not exist or may be folded elsewhere); not reclassified"
        note[nomiss] = "CAVEAT: no 'missing/don't know' category of this distribution is published for this survey; an under-sum <= 2 points is consistent with an unpublished missing group (CHECKS.md missing-group caveat, threshold post-hoc)"
        note[partial] = "POST-HOC CONVENTION: this subgroup lacks family members published elsewhere in the survey (cells with < 25 unweighted cases are suppressed by DHS); under-sum expected"
        re[nomiss | partial] = True
        f = mkflags(bad, check="C1", **{"class": "ERROR"}, ids=bad.ids, survey=bad.SurveyId,
                    indicator=fr.family, characteristic=char_str(bad.CharacteristicCategory, bad.CharacteristicLabel),
                    values="sum=" + bad.s.map(lambda x: f"{x:.2f}").astype(object) + " over " + bad.n.astype(str) + " members",
                    evidence="|sum-100|=" + bad.dev.abs().map(lambda x: f"{x:.2f}").astype(object) + " > tol " + bad.tol.map(lambda x: f"{x:.2f}").astype(object),
                    magnitude=bad.dev.abs() / bad.tol, posthoc_note=note.values,
                    class_final=np.where(re.values, "ANOMALY", "ERROR"))
        flags.append(f)
    return (pd.concat(flags, ignore_index=True) if flags else empty_flags()), tested


def pair_join(df, a, b):
    key = c_groups(df)
    A = df[df.IndicatorId == a][key + ["Value", "u", "DataId"]]
    B = df[df.IndicatorId == b][key + ["Value", "u", "DataId"]]
    j = A.merge(B, on=key, suffixes=("_a", "_b"))
    return j[j.Value_a.notna() & j.Value_b.notna()]


def check_C2(df, pairs):
    out, tested = [], 0
    for _, p in pairs.iterrows():
        j = pair_join(df, p.subset_id, p.superset_id)
        tested += len(j)
        tol = np.maximum(j.u_a, j.u_b)
        bad = j[j.Value_a > j.Value_b + tol]
        if not len(bad):
            continue
        out.append(mkflags(bad, check="C2", **{"class": "ERROR"}, ids=bad.DataId_a.astype(str) + "," + bad.DataId_b.astype(str),
                           survey=bad.SurveyId, indicator=p.subset_id + " <= " + p.superset_id,
                           characteristic=char_str(bad.CharacteristicCategory, bad.CharacteristicLabel),
                           values="subset=" + bad.Value_a.map(fmt).astype(object) + " superset=" + bad.Value_b.map(fmt).astype(object),
                           evidence=p.rationale, magnitude=(bad.Value_a - bad.Value_b) / tol[bad.index]))
    return (pd.concat(out, ignore_index=True) if out else empty_flags()), tested


def check_C3(df, comps):
    out, tested = [], 0
    for _, p in comps.iterrows():
        j = pair_join(df, p.a_id, p.b_id)
        tested += len(j)
        tol = 2 * 0.5 * np.maximum(j.u_a, j.u_b) + 0.1
        dev = j.Value_a + j.Value_b - 100
        bad = j[dev.abs() > tol]
        if not len(bad):
            continue
        out.append(mkflags(bad, check="C3", **{"class": "ERROR"}, ids=bad.DataId_a.astype(str) + "," + bad.DataId_b.astype(str),
                           survey=bad.SurveyId, indicator=p.a_id + " + " + p.b_id,
                           characteristic=char_str(bad.CharacteristicCategory, bad.CharacteristicLabel),
                           values=bad.Value_a.map(fmt).astype(object) + " + " + bad.Value_b.map(fmt).astype(object) + " = " + (bad.Value_a + bad.Value_b).map(fmt).astype(object),
                           evidence=p.rationale, magnitude=dev[bad.index].abs() / tol[bad.index]))
    return (pd.concat(out, ignore_index=True) if out else empty_flags()), tested


# ----------------------------------------------------------------------------- D
D_STATS = {}

def check_D1(df, surveys):
    """10^n jump or sign flip between consecutive surveys of the same country (national
    Total rows). Operational details (not fixed by the pre-registration, so documented):
    - consecutive = adjacent in SurveyYear order among surveys publishing the indicator;
    - 10^n jump: |log10(v2/v1)| within 0.1 of an integer n >= 1;
    - 'typical change is small': indicator median |log10 ratio| over all consecutive pairs <= 0.15;
    - materiality guard: the larger |value| >= 10 display units, and for Percent >= 1.0
      (tiny prevalences legitimately move by 10x);
    - sign flip: v1*v2 < 0 for an indicator with < 5% negative values;
    - counts (MeasurementType 'Number', mostly sample sizes) are excluded from the jump test."""
    t = df[(df.IsTotal == 1) & (df.ByVariableId == 0) & df.Value.notna()].copy()
    if "SurveyYear" not in t or t.SurveyYear.isna().all():
        t = t.merge(surveys[["SurveyId", "SurveyYear"]], on="SurveyId", how="left")
    t["cc"] = t.SurveyId.astype(str).str[:2]
    t = t.sort_values(["IndicatorId", "cc", "SurveyYear", "SurveyId"])
    g = t.groupby(["IndicatorId", "cc"], observed=True)
    t["pv"] = g.Value.shift()
    t["pid"] = g.DataId.shift()
    t["ps"] = g.SurveyId.shift()
    p = t[t.pv.notna()].copy()
    D_STATS["D1_tested"] = int(len(p))
    with np.errstate(divide="ignore", invalid="ignore"):
        p["lr"] = np.log10(np.abs(p.Value / p.pv))
    typ = p[np.isfinite(p.lr)].groupby("IndicatorId", observed=True).lr.apply(lambda x: x.abs().median())
    negshare = t.groupby("IndicatorId", observed=True).Value.apply(lambda x: (x < 0).mean())
    p["typ"] = p.IndicatorId.map(typ)
    p["neg"] = p.IndicatorId.map(negshare)
    big = np.maximum(p.Value.abs(), p.pv.abs())
    mat = (big >= 10 * p.u) & ((p.MeasurementType != "Percent") | (big >= 1.0))
    n = np.round(p.lr.abs())
    jump = (p.MeasurementType != "Number") & np.isfinite(p.lr) & (n >= 1) & ((p.lr.abs() - n).abs() <= 0.1) & (p.typ <= 0.15) & mat & (p.Value * p.pv > 0)
    flip = (p.Value * p.pv < 0) & (p.neg < 0.05)
    bad = p[jump | flip].copy()
    if not len(bad):
        return empty_flags()
    ev = np.where(flip[bad.index], "sign flip",
                  "ratio ~ 10^" + np.sign(bad.lr).map({1.0: "+", -1.0: "-"}).fillna("") + n[bad.index].astype(int).astype(str))
    return mkflags(bad, check="D1", **{"class": "ANOMALY"}, ids=bad.pid.astype("Int64").astype(str) + "," + bad.DataId.astype(str),
                   survey=bad.ps.astype(str) + " -> " + bad.SurveyId.astype(str), indicator=bad.IndicatorId,
                   characteristic="Total", values=bad.pv.map(fmt).astype(object) + " -> " + bad.Value.map(fmt).astype(object),
                   evidence=pd.Series(ev, index=bad.index) + "; indicator median |log10 change|=" + bad.typ.map(lambda x: f"{x:.3f}").astype(object),
                   magnitude=bad.lr.abs())


def check_D2(df, min_chars=10, min_distinct=5):
    """Copy signature. (a) two different surveys whose full background-characteristic value
    vectors (non-Region categories, >= min_chars rows, >= min_distinct distinct values not in
    {0,100}) are identical for the same indicator; (b) identical Total (Value, Nw, Nu) with
    Nu >= 50 in two different surveys."""
    out = []
    d = df[(df.IsTotal == 0) & (df.CharacteristicCategory != "Region") & df.Value.notna()]
    d = d[["IndicatorId", "SurveyId", "CharacteristicCategory", "CharacteristicLabel", "Value"]].copy()
    # order-independent vector signature: sum of per-row 64-bit hashes of (category, label, value)
    d["Value"] = d.Value.round(6)
    h = pd.util.hash_pandas_object(d[["CharacteristicCategory", "CharacteristicLabel", "Value"]], index=False)
    d["_h"] = h.values
    d["_nt"] = (~d.Value.isin([0.0, 100.0])).astype(int)
    g = d.groupby(["IndicatorId", "SurveyId"], observed=True).agg(sig=("_h", "sum"), n=("_h", "size"),
                                                                   nt=("_nt", "sum")).reset_index()
    g = g[(g.n >= min_chars) & (g.nt >= min_distinct)]
    D_STATS["D2_tested"] = int(len(g))
    dup = g[g.duplicated(["IndicatorId", "sig", "n"], keep=False)]
    for (ind, _, _), grp in dup.groupby(["IndicatorId", "sig", "n"], observed=True):
        sv = sorted(grp.SurveyId.astype(str))
        # exact verification of the hashed signature
        vecs = [d[(d.IndicatorId == ind) & (d.SurveyId == x)][["CharacteristicCategory", "CharacteristicLabel", "Value"]]
                .astype(str).sort_values(["CharacteristicCategory", "CharacteristicLabel"]).values.tolist() for x in sv]
        if any(v != vecs[0] for v in vecs[1:]):
            continue
        ndist = len({r[2] for r in vecs[0]} - {"0.0", "100.0"})
        if ndist < min_distinct:
            continue
        out.append(dict(check="D2", **{"class": "ANOMALY"}, class_final="ANOMALY", posthoc_check=False,
                        ids="", survey=" = ".join(sv), indicator=ind, characteristic="all non-Region background rows",
                        values=f"{int(grp.n.iloc[0])} identical values ({ndist} distinct)", evidence=f"identical background vector in {len(sv)} surveys",
                        magnitude=float(grp.n.iloc[0]), posthoc_note=""))
    t = df[(df.IsTotal == 1) & df.Value.notna() & (df.DenominatorUnweighted >= 50) & df.DenominatorWeighted.notna()]
    t = t[~t.Value.isin([0.0, 100.0])]
    dd = t[t.duplicated(["IndicatorId", "Value", "DenominatorWeighted", "DenominatorUnweighted"], keep=False)]
    for (ind, v, w, u), grp in dd.groupby(["IndicatorId", "Value", "DenominatorWeighted", "DenominatorUnweighted"], observed=True):
        sv = sorted(set(grp.SurveyId.astype(str)))
        if len(sv) < 2:
            continue
        # context: share of all Totals the two surveys have in common that are identical
        tt = df[(df.IsTotal == 1) & df.SurveyId.isin(sv[:2])][["SurveyId", "IndicatorId", "ByVariableId", "Value"]]
        m = tt[tt.SurveyId == sv[0]].merge(tt[tt.SurveyId == sv[1]], on=["IndicatorId", "ByVariableId"])
        share = float((m.Value_x == m.Value_y).mean()) if len(m) else float("nan")
        note = (f"POST-HOC context: only {100*share:.0f}% of the {len(m)} shared Totals are identical; same sample size + coincident value is likely"
                if share < 0.5 else f"{100*share:.0f}% of {len(m)} shared Totals identical -- copy signature")
        out.append(dict(check="D2", **{"class": "ANOMALY"}, class_final="ANOMALY", posthoc_check=False,
                        ids=",".join(map(str, grp.DataId)), survey=" = ".join(sv), indicator=ind, characteristic="Total",
                        values=f"value={fmt(v)} Nw={fmt(w)} Nu={fmt(u)}", evidence=f"identical Total value and both denominators in {len(sv)} surveys",
                        magnitude=float(u) * (share if share == share else 0), posthoc_note=note))
    return pd.DataFrame(out) if out else empty_flags()


# ----------------------------------------------------------------------------- annotate
def annotate(fl, df, ind, surveys):
    """Post-hoc notes for documented DHS conventions (CHECKS.md caveats + DHS guide).
    Annotations ADD to posthoc_note; class_final becomes ANOMALY only for notes that
    explain the flag (prefixed CAVEAT:)."""
    if not len(fl):
        return fl
    fl = fl.copy()
    lab = ind.drop_duplicates("IndicatorId").set_index("IndicatorId")
    first_ind = fl.indicator.astype(str).str.split(" ").str[0]
    L1 = first_ind.map(lab.Level1).fillna("")
    label = first_ind.map(lab.Label).fillna("").str.lower()

    def add(mask, text, reclass):
        fl.loc[mask, "posthoc_note"] = (fl.loc[mask, "posthoc_note"].astype(str) + "; " + text).str.lstrip("; ")
        if reclass:
            fl.loc[mask & fl["class"].isin(["ERROR", "LIKELY ERROR"]), "class_final"] = "ANOMALY"
        return mask

    # MMR from the woman's questionnaire only (sibling history): totals not decomposable
    add(fl.indicator.astype(str).str.startswith(("MM_",)) & fl.check.str.startswith("B"),
        "CAVEAT: maternal mortality estimated from the woman's sibling history only; subgroup/total relations do not hold (CHECKS.md)", True)
    # 15-49 denominator standard: men 15-59 / women 15-64 totals vs 15-49 standard
    # A2: quantities that are signed / unbounded by definition (catalogue Definition)
    defin = first_ind.map(ind.drop_duplicates("IndicatorId").set_index("IndicatorId").get("Definition", pd.Series(dtype=str))).fillna("").str.lower()
    add((fl.check == "A2") & defin.str.contains("z-score") & fl.evidence.astype(str).str.startswith("negative"),
        "POST-HOC CONVENTION: mean z-scores are negative by definition (catalogue Definition says z-score); the pre-registered 'mean < 0' rule does not apply", True)
    add((fl.check == "A2") & label.str.contains("gross") & label.str.contains("attendance"),
        "POST-HOC CONVENTION: gross attendance ratios can exceed 100 by definition (over/under-age pupils)", True)
    add((fl.check == "A2") & label.str.startswith("number of"),
        "catalogue MeasurementType is 'Percent' but the label is a count: metadata error, not a value error", False)
    # recalculated to standard definitions: across-survey comparisons may change definition
    add(fl.check.isin(["D1"]),
        "note: STATcompiler recalculates to standard definitions; a definitional change between surveys can move values", False)
    # mortality rates by background characteristics use 10-year periods vs 5-year totals
    add(fl.check.isin(["B2", "B3"]) & (L1 == "Infant and Child Mortality"),
        "CAVEAT: DHS publishes mortality by background characteristics for the 10-year period, Total for 5 years", True)
    return fl


# ----------------------------------------------------------------------------- live recheck
def pick_top(f, k=5):
    """Clearest flags: unexplained first, then largest magnitude; one per indicator topic
    (first 7 characters of the indicator id) so that one root cause does not fill the list."""
    f = f.assign(_pri=(f.class_final == f["class"]).astype(int), _topic=f.indicator.astype(str).str[:7])
    f = f.sort_values(["_pri", "magnitude"], ascending=[False, False])
    top = f.drop_duplicates("_topic").head(k)
    if len(top) < k:
        top = pd.concat([top, f.drop(index=top.index).drop_duplicates(["survey", "indicator"]).head(k - len(top))])
    return top


def live_recheck(fl, df, n_max=400, seed=0, per_check=25):
    """Re-fetch flagged (indicator, survey) combinations from the live API (the snapshot's own
    national + background queries) and compare Value / denominators for every DataId in the flag.
    Selection, per check with final class ERROR / LIKELY ERROR: the 5 flags shown in top_examples.md
    plus a random sample of `per_check` flags; capped at n_max (indicator, survey) pairs.
    <=3 concurrent requests."""
    import requests
    fl = fl.copy()
    fl["live_recheck"] = "not run"
    cand = fl[fl.class_final.isin(["ERROR", "LIKELY ERROR"]) & (fl.ids != "")]
    sel = []
    for chk, g in cand.groupby("check"):
        sel += list(pick_top(fl[fl.check == chk]).index.intersection(g.index))
        rest = g.drop(index=[i for i in sel if i in g.index])
        sel += list(rest.sample(min(per_check, len(rest)), random_state=seed).index)
    cand = cand.loc[sorted(set(sel))]
    combos = {}
    for i, r in cand.iterrows():
        for sv in str(r.survey).split(" -> "):
            for ii in str(r.indicator).replace(" <= ", " ").replace(" + ", " ").split(" "):
                if "|" in ii:  # C1 family -> fetch by DataIds' indicators instead
                    continue
                combos.setdefault((ii, sv), []).append(i)
    # C1: map DataIds back to indicators
    c1 = cand[cand.check == "C1"]
    if len(c1):
        idmap = df.set_index("DataId").IndicatorId
        for i, r in c1.iterrows():
            for did in r.ids.split(","):
                ii = idmap.get(int(did))
                if ii is not None:
                    combos.setdefault((str(ii), r.survey), []).append(i)
    keys = list(combos)[:n_max]
    S = requests.Session()
    S.headers["User-Agent"] = "dhs-data-audit/0.1 (research; python-requests)"

    def fetch1(k, bd):
        for t in range(5):
            try:
                r = S.get(API, params=dict(indicatorIds=k[0], surveyIds=k[1], breakdown=bd, perpage=5000, f="json",
                                           returnFields="DataId,IsTotal,Value,DenominatorWeighted,DenominatorUnweighted"), timeout=60)
                if r.status_code == 200:
                    return r.json()["Data"]
            except Exception:
                pass
            time.sleep(2 ** t)
        return None

    def fetch(k):
        # NB: breakdown=all returns DIFFERENT DataIds for the same cells than breakdown=background,
        # so the re-check repeats the snapshot's own queries (national + background).
        a, b = fetch1(k, "national"), fetch1(k, "background")
        if a is None or b is None:
            return k, None
        return k, [dict(d, IsTotal=1) for d in a] + [dict(d, IsTotal=0) for d in b]
    live = {}
    with ThreadPoolExecutor(3) as ex:
        for k, data in ex.map(fetch, keys):
            if data is None:
                continue
            for d in data:
                # breakdown=all mixes both DataId sequences; national rows are the IsTotal=1 rows
                live[-int(d["DataId"]) if int(d.get("IsTotal") or 0) == 1 else int(d["DataId"])] = d
    snap = df.set_index("DataId")[["Value", "DenominatorWeighted", "DenominatorUnweighted"]]
    fetched = {}
    for k in keys:
        for i in combos[k]:
            fetched[i] = True
    for i in fetched:
        ids = [int(x) for x in str(fl.at[i, "ids"]).split(",") if x and x != "<NA>"]
        status = "confirmed"
        for did in ids:
            if did not in live:
                status = "partially confirmed (some ids not refetched)"
                continue
            if did in snap.index:
                s = snap.loc[did]
                lv = live[did]
                def num(x):
                    try:
                        return float(x)
                    except (TypeError, ValueError):
                        return np.nan
                for c in ["Value", "DenominatorWeighted", "DenominatorUnweighted"]:
                    a, b = s[c], num(lv.get(c))
                    if not ((np.isnan(a) and np.isnan(b)) or a == b):
                        status = "CHANGED in live API"
        fl.at[i, "live_recheck"] = status
    return fl


# ----------------------------------------------------------------------------- outputs
METHOD_NOTES = """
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
"""


def api_url(ind, sv, bd="background", fmt_="html"):
    return f"https://api.dhsprogram.com/rest/dhs/data?indicatorIds={ind}&surveyIds={sv}&breakdown={bd}&f={fmt_}"


def top_examples(fl, path, ind, df):
    lines = ["# Top examples per check\n",
             "Up to 5 clearest flags per check (largest violation relative to tolerance, one per survey x indicator; "
             "flags whose final class is ANOMALY because of a documented caveat are listed only if no unexplained flag exists). "
             "API links: `breakdown=background` gives subgroup rows; the Total row (IsTotal=1) is in `breakdown=national`. "
             "STATcompiler (https://www.statcompiler.com/en/) has no stable deep-link format; select the survey and indicator named.\n",
             METHOD_NOTES]
    labs = ind.drop_duplicates("IndicatorId").set_index("IndicatorId").Label
    idmap = None
    for chk in sorted(fl.check.unique()):
        f = pick_top(fl[fl.check == chk])
        lines.append(f"\n## {chk}  ({len(fl[fl.check == chk])} flags; {int((fl[fl.check == chk].class_final != 'ANOMALY').sum())} not explained by a caveat)\n")
        for _, r in f.iterrows():
            inds = [x for x in str(r.indicator).replace(" <= ", " ").replace(" + ", " ").split(" ") if x]
            if "|" in str(r.indicator):  # C1 family: use member ids from DataIds
                if idmap is None:
                    idmap = df.set_index("DataId").IndicatorId
                inds = sorted({str(idmap.get(int(x))) for x in str(r.ids).split(",") if x})
            svs = str(r.survey).split(" -> ") if " -> " in str(r.survey) else str(r.survey).split(" = ")
            lines.append(f"- **{r.survey}** / `{r.indicator}` ({'; '.join(str(labs.get(i, '')) for i in inds[:3])}) / {r.characteristic}")
            lines.append(f"  - {r['values']} -- {r.evidence}")
            lines.append(f"  - class={r['class']} final={r.class_final}" + (f"; live re-check: {r.live_recheck}" if "live_recheck" in r and r.live_recheck != 'not run' else "")
                         + (f"; note: {r.posthoc_note}" if r.posthoc_note else ""))
            ind_q = ",".join(inds[:20])
            for sv in svs[:3]:
                lines.append(f"  - {api_url(ind_q, sv)}  (Total: {api_url(ind_q, sv, 'national')})")
    open(path, "w").write("\n".join(lines) + "\n")


def load_data(path):
    import pyarrow.parquet as pq
    cols = ["DataId", "IndicatorId", "IndicatorType", "Value", "CILow", "CIHigh", "DenominatorWeighted",
            "DenominatorUnweighted", "Precision", "SurveyId", "SurveyYear", "CharacteristicCategory",
            "CharacteristicLabel", "IsTotal", "ByVariableId", "MeasurementType", "Indicator", "CharacteristicId", "Breakdown"]
    have = set(pq.read_schema(path).names) if os.path.isfile(path) else set(
        pq.read_schema(os.path.join(path, sorted(f for f in os.listdir(path) if f.endswith(".parquet"))[0])).names)
    cols = [c for c in cols if c in have]
    t = pq.read_table(path, columns=cols, read_dictionary=[c for c in cols if c in STR_COLS])
    df = t.to_pandas()
    if "MeasurementType" not in df:  # raw parts (dev runs): join from the catalogue
        ind = pd.read_csv(os.path.join(ROOT, "data", "indicators.csv"), dtype=str, keep_default_na=False)
        mt = ind.drop_duplicates("IndicatorId").set_index("IndicatorId").MeasurementType
        df["MeasurementType"] = df.IndicatorId.astype(str).map(mt).astype("category")
    if "CharacteristicId" in df:
        df["CharacteristicId"] = df.CharacteristicId.astype("float64").fillna(-1).astype("int64")
    for c in ["Precision", "IsTotal", "ByVariableId", "SurveyYear"]:
        df[c] = df[c].astype("float32").fillna(0).astype("int16" if c != "SurveyYear" else "int32") if c != "Precision" else df[c].astype("float32")
    df["DataId"] = df.DataId.astype("int64")
    # DataIds are NOT unique across breakdowns (national and background use separate
    # sequences). Internally, national-breakdown rows get a negative id: id = -DataId.
    if "Breakdown" in df:
        df.loc[(df.Breakdown == "national").values, "DataId"] *= -1
        df = df.drop(columns="Breakdown")
    df["u"] = unit(df.Precision).astype("float32")
    for c in ["CharacteristicCategory", "CharacteristicLabel"]:
        cat = df[c].astype("category")
        new = pd.Index(cat.cat.categories.astype(str).str.strip())
        uniq = pd.Index(new.unique())
        codes = np.where(cat.cat.codes.values >= 0, uniq.get_indexer(new)[cat.cat.codes.values], -1)
        df[c] = pd.Categorical.from_codes(codes, categories=uniq)
    for c in ["IndicatorId", "SurveyId", "MeasurementType", "IndicatorType"]:
        if c in df:
            df[c] = df[c].astype("category")
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "data", "dhs.parquet"))
    ap.add_argument("--recheck", type=int, default=400, help="max (indicator,survey) combos to re-fetch live; 0 = skip")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    df = load_data(a.data)
    ind = pd.read_csv(os.path.join(ROOT, "data", "indicators.csv"), dtype=str, keep_default_na=False)
    surveys = pd.read_csv(os.path.join(ROOT, "data", "surveys.csv"), dtype=str, keep_default_na=False)
    for _, r in surveys.iterrows():
        SURVEY_AGE[r.SurveyId] = tuple(int(pd.to_numeric(x, errors="coerce")) if pd.notna(pd.to_numeric(x, errors="coerce")) else 49
                                       for x in (r.MaxAgeWomen, r.MaxAgeMen))
    print(f"loaded {len(df):,} rows in {time.time()-t0:.0f}s", flush=True)
    stats = {"rows": int(len(df)), "rows_with_CI_fields": int((df.CILow.notna() & df.CIHigh.notna()).sum())}
    F = []
    x1, df = check_X1(df); F.append(x1); stats["X1_tested"] = stats["rows"]
    F.append(check_X2(ind)); stats["X2_tested"] = int(ind.IndicatorId.nunique())
    stats["rows_after_dedup"] = int(len(df))
    F.append(check_A1(df)); stats["A1_tested"] = stats["rows_with_CI_fields"]
    f, P = check_A1x(df, ind); F.append(f); stats["A1x_pairs"] = int(len(P))
    F.append(check_A2(df)); stats["A2_tested"] = int(df.MeasurementType.isin(["Percent", "Rate", "Number", "Mean", "Median"]).sum())
    F.append(check_A3(df)); stats["A3_tested"] = int((df.DenominatorWeighted.notna() | df.DenominatorUnweighted.notna()).sum())
    F.append(check_A4(df)); stats["A4_tested"] = int(((df.MeasurementType == "Percent") & df.DenominatorUnweighted.notna()).sum())
    print("A done", flush=True)
    parts = load_partitions()
    B1, B1w, B2, B3, bst = check_B(df, parts)
    F += [B1, B1w, B2, B3]; stats.update(bst)
    print("B done", flush=True)
    fam = build_families(ind)
    famres = resolve_families(df, fam)
    famres.to_csv(os.path.join(CHK, "distribution_families.csv"), index=False)
    c1, n = check_C1(df, famres, fam); F.append(c1); stats["C1_tested"] = int(n)
    stats["C1_families_used"] = int((famres.status == "used").sum())
    pairs = pd.read_csv(os.path.join(CHK, "nesting_pairs.csv"), dtype=str)
    missing = set(pairs.subset_id) | set(pairs.superset_id)
    missing -= set(ind.IndicatorId)
    if missing:
        print("WARNING nesting ids not in catalogue:", missing)
    c2, n = check_C2(df, pairs); F.append(c2); stats["C2_tested"] = int(n)
    comps = pd.read_csv(os.path.join(CHK, "complement_pairs.csv"), dtype=str)
    c3, n = check_C3(df, comps); F.append(c3); stats["C3_tested"] = int(n)
    print("C done", flush=True)
    F.append(check_D1(df, surveys)); F.append(check_D2(df)); stats.update(D_STATS)
    print("D done", flush=True)
    fl = pd.concat([f for f in F if len(f)], ignore_index=True)
    fl = annotate(fl, df, ind, surveys)
    if a.recheck:
        fl = live_recheck(fl, df, n_max=a.recheck)
    else:
        fl["live_recheck"] = "not run"
    for c in fl.columns:
        if c not in ("magnitude", "posthoc_check"):
            fl[c] = fl[c].astype(str)
    fl["magnitude"] = pd.to_numeric(fl.magnitude, errors="coerce")
    fl.to_parquet(os.path.join(OUT, "flags.parquet"), compression="zstd", index=False)
    summ = fl.groupby(["check", "class", "class_final", "posthoc_check"]).size().rename("n_flags").reset_index()
    allchecks = ["A1", "A1x", "A2", "A3", "A4", "B1", "B1w", "B2", "B3", "C1", "C2", "C3", "D1", "D2", "X1", "X2"]
    zero = [c for c in allchecks if c not in set(summ.check)]
    summ = pd.concat([summ, pd.DataFrame(dict(check=zero, n_flags=0))], ignore_index=True)
    rc = fl.groupby(["check", "class", "class_final", "live_recheck"]).size().unstack(fill_value=0)
    rc.columns = ["recheck: " + c for c in rc.columns]
    summ = summ.merge(rc.reset_index(), on=["check", "class", "class_final"], how="left")
    # distinct survey x indicator pairs behind the flags (many flags share one root cause)
    summ = summ.merge(fl.groupby(["check", "class", "class_final"]).apply(
        lambda g: g[["survey", "indicator"]].drop_duplicates().shape[0]).rename("n_survey_indicator").reset_index(),
        on=["check", "class", "class_final"], how="left")
    summ["n_tested"] = summ.check.map(lambda c: stats.get(f"{c}_tested", ""))
    summ = summ.sort_values(["check", "class_final"]).fillna({"class": "", "class_final": ""})
    summ.to_csv(os.path.join(OUT, "flags_summary.csv"), index=False)
    json.dump(stats, open(os.path.join(OUT, "run_stats.json"), "w"), indent=1)
    top_examples(fl, os.path.join(OUT, "top_examples.md"), ind, df)
    print(summ.to_string())
    print(f"done in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
