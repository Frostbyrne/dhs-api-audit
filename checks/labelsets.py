#!/usr/bin/env python3
"""Verify partition label sets from the data: for each CharacteristicCategory, count the
distinct label sets published per (survey x indicator). Writes checks/labelsets.csv (top
sets per category) which was used to write checks/partitions.csv by hand.

    python checks/labelsets.py [data/dhs.parquet | data/parts]
"""
import os, sys
import pandas as pd
import pyarrow.dataset as ds

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "dhs.parquet")
cats = sys.argv[2].split(",") if len(sys.argv) > 2 else None
d = ds.dataset(src, format="parquet")
cols = ["SurveyId", "IndicatorId", "ByVariableId", "CharacteristicCategory", "CharacteristicLabel", "IsTotal"]
t = d.to_table(columns=cols, filter=(ds.field("IsTotal") == 0))
df = t.to_pandas()
df = df[df.CharacteristicCategory != "Region"]
if cats:
    df = df[df.CharacteristicCategory.isin(cats)]
df["CharacteristicLabel"] = df.CharacteristicLabel.astype(str).str.strip()
g = (df.sort_values("CharacteristicLabel")
       .groupby(["CharacteristicCategory", "SurveyId", "IndicatorId", "ByVariableId"], observed=True)
       .CharacteristicLabel.agg(lambda x: "|".join(x)).rename("labelset").reset_index())
c = g.groupby(["CharacteristicCategory", "labelset"]).agg(n_groups=("SurveyId", "size"),
                                                          n_surveys=("SurveyId", "nunique")).reset_index()
tot = c.groupby("CharacteristicCategory").n_groups.transform("sum")
c["share_of_category"] = (c.n_groups / tot).round(4)
c = c.sort_values(["CharacteristicCategory", "n_groups"], ascending=[True, False])
c = c.groupby("CharacteristicCategory").head(8)
c.to_csv(os.path.join(ROOT, "checks", "labelsets.csv"), index=False)
print(c.groupby("CharacteristicCategory").n_groups.sum().sort_values(ascending=False).head(40).to_string())
