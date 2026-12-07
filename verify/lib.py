"""Helpers for independent verification: live API fetch (cached) + filtered local reads."""
import hashlib, json, os, time, urllib.parse
import requests
import pyarrow.parquet as pq
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(ROOT, "cache")
os.makedirs(CACHE, exist_ok=True)
API = "https://api.dhsprogram.com/rest/dhs/"
UA = {"User-Agent": "Mozilla/5.0 (compatible; data-audit-client/1.0)"}
S = requests.Session(); S.headers.update(UA)

FIELDS = ("DataId,Indicator,IndicatorId,Value,DenominatorWeighted,DenominatorUnweighted,"
          "SurveyId,CharacteristicCategory,CharacteristicLabel,IsTotal,IsPreferred,ByVariableLabel,"
          "Precision,CILow,CIHigh,CharacteristicId,CharacteristicOrder,ByVariableId")


def get(endpoint, **params):
    params.setdefault("f", "json")
    key = hashlib.sha1((endpoint + json.dumps(params, sort_keys=True)).encode()).hexdigest()
    fn = os.path.join(CACHE, key + ".json")
    if os.path.exists(fn):
        return json.load(open(fn))
    for attempt in range(5):
        try:
            r = S.get(API + endpoint, params=params, timeout=120)
            r.raise_for_status()
            d = r.json()
            json.dump(d, open(fn, "w"))
            return d
        except Exception as e:
            time.sleep(2 ** attempt)
    raise RuntimeError(f"fetch failed {endpoint} {params}")


def live(ind, survey, breakdown="all"):
    """Live API rows for indicator(s) x survey. breakdown national/background/all."""
    out = []
    bds = ["national", "background"] if breakdown == "all" else [breakdown]
    for bd in bds:
        page = 1
        while True:
            d = get("data", indicatorIds=ind, surveyIds=survey, breakdown=bd, perpage=5000,
                    page=page, returnFields=FIELDS)
            for row in d.get("Data", []):
                row["Breakdown"] = bd
                out.append(row)
            if page >= d.get("TotalPages", 1):
                break
            page += 1
    return pd.DataFrame(out)


def url(ind, survey, bd="background"):
    return (f"{API}data?indicatorIds={ind}&surveyIds={survey}&breakdown={bd}&f=html")


def local(inds=None, surveys=None, cols=None):
    filt = []
    if inds is not None:
        filt.append(("IndicatorId", "in", list(inds)))
    if surveys is not None:
        filt.append(("SurveyId", "in", list(surveys)))
    return pq.read_table(os.path.join(ROOT, "..", "data", "dhs.parquet"), filters=filt or None,
                         columns=cols).to_pandas()


def pubs(survey):
    return get("publications", surveyIds=survey)["Data"]


NUMS = ["Value", "DenominatorWeighted", "DenominatorUnweighted", "CILow", "CIHigh", "Precision",
        "IsTotal", "IsPreferred", "CharacteristicId", "CharacteristicOrder", "ByVariableId", "DataId"]


def clean(d):
    for c in NUMS:
        if c in d:
            d[c] = pd.to_numeric(d[c].replace("", None), errors="coerce")
    return d
