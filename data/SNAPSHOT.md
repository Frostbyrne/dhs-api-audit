# DHS STATcompiler API snapshot

## Pre-pull size estimate (written before the full pull)

Method: `python fetch/fetch_dhs.py estimate --n 80 --seed 1` (details in `data/estimate.json`).
80 indicator IDs sampled uniformly (seed 1) from the 4,655 rows of `/rest/dhs/indicators`;
`RecordCount` taken for `breakdown=national` and `breakdown=background` (perpage=1).
Bytes/row measured by fully fetching the two largest sampled indicators with the
trimmed `returnFields` list and writing zstd parquet.

| quantity | value |
|---|---|
| indicators in catalogue | 4,655 (33 duplicated IndicatorId rows in the catalogue) |
| mean rows per indicator (national + background) | ~5,390 |
| projected rows, all indicators | ~25.1 M |
| measured parquet size | ~12.8 bytes/row (zstd) |
| **projected size, all indicators** | **~323 MB compressed** |
| projected size, core topics, IndicatorType I/D only (2,287 indicators) | ~191 MB |

Decision: the projection (323 MB) is below the 400 MB threshold, so **all indicators** are
pulled (`--scope all`). Subnational breakdown is not pulled separately (see below).

Probe findings that shaped the fetch:
- `breakdown=background` returns background characteristics **including the `Region`
  category**, but **not** the Total row (IsTotal=1). The Total comes from
  `breakdown=national`. Both are fetched; column `Breakdown` records which.
- For CN_NUTS_C_HA2: `all` = 12,539 = national 254 + background 12,285; `subnational`
  = 3,380 = exactly the Region rows already in background. So subnational is not fetched
  separately.

## Actual pull (2026-12-07, 06:12-07:02 local)

Command: `python fetch/fetch_dhs.py pull --scope all` then `python fetch/fetch_dhs.py merge --consume`.

| quantity | value |
|---|---|
| scope | all 4,622 distinct IndicatorIds in the catalogue x all surveys; `breakdown=national` + `breakdown=background` |
| rows in `data/dhs.parquet` | **20,995,078** (837,386 national Total rows + 20,157,692 background rows) |
| distinct surveys / indicators with data | 377 / 4,487 |
| file size | **220.3 MB** (zstd level 9, 448 row groups, sorted by indicator, survey, characteristic) |
| IsPreferred = 0 rows | 4,355,370 (alternative estimates, e.g. other reference periods; kept) |
| rows with CILow/CIHigh populated | 119,862 (0.6%) |

Other files: `data/indicators.csv` (4,655 catalogue rows), `data/surveys.csv` (377 surveys),
`data/fetch_log.tsv` (per unit: breakdown, batch, API RecordCount, rows received, rows after
DataId de-duplication, status), `data/fetch_plan.json` (the indicator batches), `data/estimate.json`.

Completeness: for every unit, rows received equals the API `RecordCount`. 16 units show
`MISMATCH` after de-duplication. All 16 are batches holding an IndicatorId that appears twice in
the catalogue (the plan listed it twice, so its rows were fetched twice). The duplicates were removed
on DataId. No rows are missing.

Fetch notes:
- Requests: single-indicator queries, perpage=5000, `returnFields` trimmed. Up to 3 concurrent,
  exponential backoff, generic User-Agent. Multi-indicator queries were ~10x slower server-side, so the
  fetcher switched to single-indicator requests after 47 units. The output is the same.
- `MeasurementType`, `Level1-3`, `NumberScale` and the catalogue label (`IndicatorLabelMeta`) are
  joined from the catalogue. The data endpoint does not return MeasurementType.
- **DataId is not unique across breakdowns**: national and background rows use separate id
  sequences (831k collisions). Use (Breakdown, DataId) as the key.
- The catalogue has 33 duplicated IndicatorId rows (see the post-hoc check X2 in out/).
