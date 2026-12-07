#!/usr/bin/env python3
"""Resumable fetcher for the DHS Program STATcompiler API.

Usage (run from repo root, inside .venv):
    python fetch/fetch_dhs.py meta        # data/indicators.csv, data/surveys.csv
    python fetch/fetch_dhs.py estimate    # sample-based size estimate -> data/estimate.json
    python fetch/fetch_dhs.py pull [--scope all|core]   # resumable; parts in data/parts/
    python fetch/fetch_dhs.py merge       # data/parts/*.parquet -> data/dhs.parquet

Design
- Work unit = (breakdown, batch of BATCH indicator ids). Each unit is paged
  (perpage=5000) and written as ONE zstd parquet part (tmp file + atomic rename).
  A unit whose part file exists is skipped -> resumable after any interruption.
- breakdown=national gives the Total rows (IsTotal=1); breakdown=background gives
  all background-characteristic rows (incl. the Region category) but NOT the Total.
  Both are fetched. breakdown=subnational is not fetched separately: in probes it was
  a subset of background (Region rows) -- see data/SNAPSHOT.md.
- No raw JSON is kept: each page is parsed and appended to an in-memory list for the
  unit only, then written compressed.
- Completeness: rows are de-duplicated on DataId and the count is compared to the
  API RecordCount; mismatches are logged to data/parts/_log.tsv.
- Politeness: <=3 concurrent requests, exponential backoff, generic User-Agent.
"""
import argparse, json, os, random, sys, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
import requests

BASE = "https://api.dhsprogram.com/rest/dhs/"
UA = "dhs-data-audit/0.1 (research; python-requests)"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
PARTS = os.path.join(DATA, "parts")
BATCH = 20
MAXW = 3

FIELDS = ("DataId,Indicator,IndicatorId,IndicatorType,Value,CILow,CIHigh,"
          "DenominatorWeighted,DenominatorUnweighted,Precision,SurveyId,SurveyType,"
          "SurveyYear,SurveyYearLabel,CountryName,DHS_CountryCode,CharacteristicId,"
          "CharacteristicCategory,CharacteristicLabel,CharacteristicOrder,IsTotal,"
          "IsPreferred,ByVariableId,ByVariableLabel,RegionId,LevelRank")
NUM = ["Value", "CILow", "CIHigh", "DenominatorWeighted", "DenominatorUnweighted"]
INT = ["DataId", "Precision", "SurveyYear", "CharacteristicId", "CharacteristicOrder",
       "IsTotal", "IsPreferred", "ByVariableId"]

CORE_LEVEL1 = {  # topics prioritised if the full pull is too big (see SNAPSHOT.md)
    "Child Nutrition", "Adult Nutrition", "Infant and Child Mortality", "Child Health",
    "Family Planning", "Reproductive Health", "HIV/AIDS", "Malaria",
    "Water and Sanitation", "Education", "Adult and Maternal Mortality",
}

_sess = threading.local()


def session():
    if not hasattr(_sess, "s"):
        s = requests.Session()
        s.headers["User-Agent"] = UA
        s.headers["Accept-Encoding"] = "gzip"
        _sess.s = s
    return _sess.s


def get(ep, params, tries=8):
    p = dict(f="json", **params)
    for k in range(tries):
        try:
            r = session().get(BASE + ep, params=p, timeout=180)
            if r.status_code == 200:
                return r.json()
            if r.status_code not in (429, 500, 502, 503, 504):
                r.raise_for_status()
        except (requests.RequestException, ValueError) as e:
            err = e
        time.sleep(min(120, 2 ** k + random.random()))
    raise RuntimeError(f"giving up on {ep} {params}")


def allpages(ep, **kw):
    out, p = [], 1
    while True:
        j = get(ep, dict(perpage=5000, page=p, **kw))
        out += j["Data"]
        if p >= j["TotalPages"]:
            return out
        p += 1


def to_frame(rows):
    df = pd.DataFrame(rows)
    for c in FIELDS.split(","):
        if c not in df:
            df[c] = None
    for c in NUM:
        df[c] = pd.to_numeric(df[c].replace("", None), errors="coerce").astype("float64")
    for c in INT:
        df[c] = pd.to_numeric(df[c].replace("", None), errors="coerce").astype("Int64")
    for c in df.columns:
        if c not in NUM and c not in INT:
            df[c] = df[c].astype("string")
    return df


def cmd_meta(a):
    os.makedirs(DATA, exist_ok=True)
    pd.DataFrame(allpages("indicators")).to_csv(os.path.join(DATA, "indicators.csv"), index=False)
    pd.DataFrame(allpages("surveys")).to_csv(os.path.join(DATA, "surveys.csv"), index=False)
    print("meta written")


def load_ind():
    return pd.read_csv(os.path.join(DATA, "indicators.csv"), dtype=str, keep_default_na=False)


def cmd_estimate(a):
    ind = load_ind()
    rng = random.Random(a.seed)
    ids = sorted(ind.IndicatorId)
    sample = rng.sample(ids, a.n)

    def cnt(i):
        n = get("data", dict(indicatorIds=i, breakdown="national", perpage=1))["RecordCount"]
        b = get("data", dict(indicatorIds=i, breakdown="background", perpage=1))["RecordCount"]
        return i, n, b
    res = []
    with ThreadPoolExecutor(MAXW) as ex:
        for r in ex.map(cnt, sample):
            res.append(r)
    # bytes/row: fully fetch two sampled indicators and write parquet
    big = sorted(res, key=lambda r: -r[2])[: 2]
    rows = []
    for i, _, _ in big:
        for bd in ("national", "background"):
            rows += allpages("data", indicatorIds=i, breakdown=bd, returnFields=FIELDS)
    tmp = os.path.join(DATA, "_est.parquet")
    to_frame(rows).to_parquet(tmp, compression="zstd", index=False)
    bpr = os.path.getsize(tmp) / len(rows)
    os.remove(tmp)
    s = pd.DataFrame(res, columns=["IndicatorId", "national", "background"]).merge(
        ind[["IndicatorId", "IndicatorType", "Level1"]], on="IndicatorId")
    mean_rows = (s.national + s.background).mean()
    est_rows = mean_rows * len(ind)
    core = ind[ind.IndicatorType.isin(["I", "D"]) & ind.Level1.isin(CORE_LEVEL1)]
    sc = s[s.IndicatorType.isin(["I", "D"]) & s.Level1.isin(CORE_LEVEL1)]
    core_rows = (sc.national + sc.background).mean() * len(core) if len(sc) else float("nan")
    out = dict(sample_n=a.n, seed=a.seed, n_indicators=len(ind),
               mean_rows_per_indicator=mean_rows, est_total_rows=est_rows,
               bytes_per_row_parquet_zstd=bpr, est_total_mb=est_rows * bpr / 1e6,
               n_core_indicators=len(core), est_core_rows=core_rows,
               est_core_mb=core_rows * bpr / 1e6,
               sample=s.to_dict("records"))
    json.dump(out, open(os.path.join(DATA, "estimate.json"), "w"), indent=1)
    print({k: v for k, v in out.items() if k != "sample"})


def unit_path(bd, k):
    return os.path.join(PARTS, f"{bd}_{k:04d}.parquet")


_log_lock = threading.Lock()


def do_unit(bd, k, ids):
    path = unit_path(bd, k)
    if os.path.exists(path):
        return bd, k, -1
    # one request stream per indicator: single-indicator queries are ~10x faster
    # server-side than multi-indicator ones (measured 0.35 s vs 8 s for a 5000-row page)
    rows, rc = [], 0
    for one in ids:
        p = 1
        while True:
            j = get("data", dict(indicatorIds=one, breakdown=bd, perpage=5000,
                                 page=p, returnFields=FIELDS))
            if p == 1:
                rc += j["RecordCount"]
            rows += j["Data"]
            if p >= j["TotalPages"]:
                break
            p += 1
    df = to_frame(rows) if rows else to_frame([{c: None for c in FIELDS.split(",")}]).iloc[:0]
    nraw = len(df)
    df = df.drop_duplicates("DataId")
    df["Breakdown"] = bd
    df = df.sort_values(["IndicatorId", "SurveyId", "CharacteristicOrder", "ByVariableId"],
                        kind="stable").reset_index(drop=True)
    with _log_lock, open(os.path.join(PARTS, "_log.tsv"), "a") as f:
        f.write(f"{bd}\t{k}\t{rc}\t{nraw}\t{len(df)}\t{'OK' if len(df)==rc else 'MISMATCH'}\n")
    tmp = path + ".tmp"
    df.to_parquet(tmp, compression="zstd", index=False)
    os.replace(tmp, path)
    return bd, k, len(df)


def cmd_pull(a):
    os.makedirs(PARTS, exist_ok=True)
    ind = load_ind()
    if a.scope == "core":
        ind = ind[ind.IndicatorType.isin(["I", "D"]) & ind.Level1.isin(CORE_LEVEL1)]
    ids = sorted(ind.IndicatorId)
    batches = [ids[i:i + BATCH] for i in range(0, len(ids), BATCH)]
    json.dump(dict(scope=a.scope, batch=BATCH, n_ids=len(ids), batches=batches),
              open(os.path.join(PARTS, "_plan.json"), "w"))
    units = [(bd, k, b) for k, b in enumerate(batches) for bd in ("national", "background")]
    done = 0
    t0 = time.time()
    with ThreadPoolExecutor(MAXW) as ex:
        futs = [ex.submit(do_unit, *u) for u in units]
        for f in as_completed(futs):
            bd, k, n = f.result()
            done += 1
            if done % 20 == 0 or n > 0 and done < 5:
                print(f"{done}/{len(units)} {bd} {k} rows={n} {time.time()-t0:.0f}s", flush=True)
    print("pull complete")


def cmd_merge(a):
    import pyarrow.parquet as pq
    import pyarrow as pa
    files = sorted(f for f in os.listdir(PARTS) if f.endswith(".parquet"))
    ind = load_ind()[["IndicatorId", "MeasurementType", "Level1", "Level2", "Level3",
                      "NumberScale", "Label"]].drop_duplicates("IndicatorId")
    ind = ind.rename(columns={"Label": "IndicatorLabelMeta"})
    out = os.path.join(DATA, "dhs.parquet")
    writer = None
    n = 0
    for fn in files:
        df = pd.read_parquet(os.path.join(PARTS, fn))
        if not len(df):
            continue
        df = df.merge(ind, on="IndicatorId", how="left")
        for c in ind.columns:
            df[c] = df[c].astype("string")
        t = pa.Table.from_pandas(df, preserve_index=False)
        if writer is None:
            schema = t.schema
            writer = pq.ParquetWriter(out + ".tmp", schema, compression="zstd",
                                      compression_level=9)
        writer.write_table(t.cast(schema), row_group_size=1_000_000)
        n += len(df)
        if a.consume:  # keep disk footprint low: drop each part once written
            os.remove(os.path.join(PARTS, fn))
    writer.close()
    os.replace(out + ".tmp", out)
    print(f"merged {len(files)} parts, {n} rows -> {out} ({os.path.getsize(out)/1e6:.1f} MB)")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("meta")
    e = sp.add_parser("estimate")
    e.add_argument("--n", type=int, default=80)
    e.add_argument("--seed", type=int, default=1)
    p = sp.add_parser("pull")
    p.add_argument("--scope", choices=["all", "core"], default="all")
    m = sp.add_parser("merge")
    m.add_argument("--consume", action="store_true",
                   help="delete each part after it is written (halves peak disk use)")
    a = ap.parse_args()
    {"meta": cmd_meta, "estimate": cmd_estimate, "pull": cmd_pull, "merge": cmd_merge}[a.cmd](a)


if __name__ == "__main__":
    main()
