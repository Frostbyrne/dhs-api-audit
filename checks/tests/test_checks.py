"""Unit tests on synthetic data:  python -m unittest discover -s checks/tests"""
import os, sys, unittest
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import run_checks as rc  # noqa: E402


def row(**kw):
    base = dict(DataId=0, IndicatorId="X", IndicatorType="I", Indicator="x", MeasurementType="Percent",
                Value=10.0, CILow=np.nan, CIHigh=np.nan, DenominatorWeighted=np.nan, DenominatorUnweighted=np.nan,
                Precision=1, SurveyId="AA2000DHS", SurveyYear=2000, CharacteristicCategory="Total",
                CharacteristicLabel="Total", IsTotal=0, ByVariableId=0)
    base.update(kw)
    return base


def frame(rows):
    for i, r in enumerate(rows):
        r.setdefault("DataId", i + 1)
        if r["DataId"] == 0:
            r["DataId"] = i + 1
    return rc.prep(pd.DataFrame(rows))


PARTS = pd.DataFrame([dict(partition_id="residence", category="Residence", labels="Urban|Rural", optional_labels="Missing", shortfall_caveat=""),
                      dict(partition_id="wealth5", category="Wealth quintile", labels="Lowest|Second|Middle|Fourth|Highest", optional_labels="", shortfall_caveat=""),
                      dict(partition_id="edu2", category="Education (2 groups)", labels="Low|High", optional_labels="", shortfall_caveat="missing")])
PARTS["req"] = PARTS.labels.str.split("|")
PARTS["opt"] = PARTS.optional_labels.str.split("|").map(lambda x: [s for s in x if s])


def survey(total, parts, ind="X", sid="AA2000DHS", cat="Residence", mt="Percent"):
    """total=(value, Nw, Nu); parts={label: (value, Nw, Nu)}"""
    rows = [row(IndicatorId=ind, SurveyId=sid, IsTotal=1, Value=total[0], DenominatorWeighted=total[1],
                DenominatorUnweighted=total[2], MeasurementType=mt)]
    for lab, (v, w, u) in parts.items():
        rows.append(row(IndicatorId=ind, SurveyId=sid, CharacteristicCategory=cat, CharacteristicLabel=lab,
                        Value=v, DenominatorWeighted=w, DenominatorUnweighted=u, MeasurementType=mt))
    return rows


class TestA(unittest.TestCase):
    def test_A1(self):
        df = frame([row(Value=5, CILow=4, CIHigh=6), row(Value=7, CILow=4, CIHigh=6),
                    row(Value=5, CILow=6, CIHigh=4), row(Value=6.1, CILow=4, CIHigh=6)])
        f = rc.check_A1(df)
        self.assertEqual(sorted(f.ids), ["2", "3"])  # 6.1 within 1 unit tolerance

    def test_A1x(self):
        ind = pd.DataFrame([dict(IndicatorId="B", IndicatorType="I", Label="Infant mortality rate"),
                            dict(IndicatorId="BL", IndicatorType="C", Label="Infant mortality rate - CI lower bound (-2SE)"),
                            dict(IndicatorId="BU", IndicatorType="C", Label="Infant mortality rate - CI upper bound (+2SE)")])
        df = frame([row(IndicatorId="B", Value=50), row(IndicatorId="BL", Value=40), row(IndicatorId="BU", Value=45),
                    row(IndicatorId="B", Value=50, SurveyId="BB"), row(IndicatorId="BL", Value=40, SurveyId="BB"),
                    row(IndicatorId="BU", Value=60, SurveyId="BB")])
        f, P = rc.check_A1x(df, ind)
        self.assertEqual(len(P), 2)
        self.assertEqual(list(f.survey), ["AA2000DHS"])
        self.assertTrue(f.posthoc_check.all())

    def test_A2(self):
        df = frame([row(Value=100.0), row(Value=100.1), row(Value=-0.1), row(MeasurementType="Rate", Value=-1),
                    row(MeasurementType="Rate", Value=150), row(MeasurementType="Ratio", Value=-1)])
        f = rc.check_A2(df)
        self.assertEqual(sorted(f.ids), ["2", "3", "4"])

    def test_A3(self):
        df = frame([row(DenominatorWeighted=-1), row(DenominatorUnweighted=10.5), row(DenominatorUnweighted=10),
                    row(DenominatorUnweighted=-3)])
        self.assertEqual(sorted(rc.check_A3(df).ids), ["1", "2", "4"])

    def test_A4(self):
        df = frame([row(DenominatorUnweighted=0, Value=5), row(DenominatorUnweighted=0, Value=np.nan),
                    row(DenominatorUnweighted=0, Value=5, MeasurementType="Mean")])
        self.assertEqual(list(rc.check_A4(df).ids), ["1"])


class TestB(unittest.TestCase):
    def test_consistent_passes(self):
        # Total = (20*100 + 40*300)/400 = 35
        df = frame(survey((35.0, 400, 400), {"Urban": (20.0, 100, 100), "Rural": (40.0, 300, 300)}))
        B1, B1w, B2, B3, st = rc.check_B(df, PARTS)
        self.assertEqual(len(B1) + len(B1w) + len(B2) + len(B3), 0)
        self.assertEqual(st["B1_tested"], 1)

    def test_B1_over_and_short(self):
        rows = survey((35.0, 400, 400), {"Urban": (20.0, 100, 150), "Rural": (40.0, 300, 300)})  # sum 450 > 400
        rows += survey((35.0, 400, 400), {"Urban": (20.0, 100, 50), "Rural": (40.0, 300, 300)}, sid="BB")  # short
        rows += survey((35.0, 400, 400), {"Urban": (20.0, 100, 101), "Rural": (40.0, 300, 300)}, sid="CC")  # 1 case: ok
        rows += survey((35.0, 400, 400), {"Low": (20.0, 100, 88), "High": (40.0, 300, 300)}, sid="DD", cat="Education (2 groups)")  # 3% short
        rows += survey((35.0, 400, 400), {"Low": (20.0, 100, 50), "High": (40.0, 300, 300)}, sid="EE", cat="Education (2 groups)")  # 12.5% short
        B1, *_ = rc.check_B(frame(rows), PARTS)
        self.assertEqual(sorted(B1.survey), ["AA2000DHS", "BB", "DD", "EE"])
        cf = dict(zip(B1.survey, B1.class_final))
        self.assertEqual(cf["AA2000DHS"], "ERROR")  # over-sum: never explained
        self.assertEqual(cf["BB"], "ERROR")  # residence cannot have a missing group
        self.assertEqual(cf["DD"], "ANOMALY")  # small shortfall, education: missing-group caveat
        self.assertEqual(cf["EE"], "ERROR")  # shortfall too large for a missing group

    def test_B2_B3(self):
        rows = survey((50.0, 400, 400), {"Urban": (20.0, 100, 100), "Rural": (40.0, 300, 300)})  # outside range
        rows += survey((30.0, 400, 400), {"Urban": (20.0, 100, 100), "Rural": (40.0, 300, 300)}, sid="BB")  # in range, wrong mean
        rows += survey((35.1, 400, 400), {"Urban": (20.0, 100, 100), "Rural": (40.0, 300, 300)}, sid="CC")  # rounding ok
        _, _, B2, B3, _ = rc.check_B(frame(rows), PARTS)
        self.assertEqual(list(B2.survey), ["AA2000DHS"])
        self.assertEqual(sorted(B3.survey), ["AA2000DHS", "BB"])
        self.assertTrue((B3["class"] == "LIKELY ERROR").all())

    def test_incomplete_partition_skipped(self):
        rows = survey((50.0, 400, 400), {"Lowest": (20.0, 100, 100), "Second": (40.0, 300, 300)}, cat="Wealth quintile")
        B1, B1w, B2, B3, st = rc.check_B(frame(rows), PARTS)
        self.assertEqual(st.get("B_groups_matched", 0), 0)

    def test_extra_label_skipped(self):
        rows = survey((50.0, 400, 400), {"Urban": (20.0, 100, 100), "Rural": (40.0, 300, 300), "Peri-urban": (1, 1, 1)})
        *_, st = rc.check_B(frame(rows), PARTS)
        self.assertEqual(st.get("B_groups_matched", 0), 0)

    def test_optional_missing_included(self):
        rows = survey((35.0, 410, 410), {"Urban": (20.0, 100, 100), "Rural": (40.0, 300, 300), "Missing": (35.0, 10, 10)})
        B1, B1w, B2, B3, st = rc.check_B(frame(rows), PARTS)
        self.assertEqual(st["B1_tested"], 1)
        self.assertEqual(len(B1), 0)

    def test_composition_and_se_excluded(self):
        rows = survey((100.0, 400, 400), {"Urban": (25.0, 100, 100), "Rural": (75.0, 300, 300)})
        rows += [dict(r, IndicatorType="E") for r in survey((50.0, 400, 400), {"Urban": (20.0, 100, 100), "Rural": (40.0, 300, 300)}, ind="SEI", sid="SE")]
        _, _, B2, B3, st = rc.check_B(frame(rows), PARTS)
        self.assertEqual(len(B2) + len(B3), 0)
        self.assertEqual(st["B2_excluded_composition"], 1)

    def test_mean_not_rate(self):
        rows = survey((50.0, 400, 400), {"Urban": (20.0, 100, 100), "Rural": (40.0, 300, 300)}, mt="Rate")
        _, _, B2, B3, _ = rc.check_B(frame(rows), PARTS)
        self.assertEqual(len(B2) + len(B3), 0)


class TestC(unittest.TestCase):
    def setUp(self):
        self.ind = pd.DataFrame([
            dict(IndicatorId="TOT", IndicatorType="T", Label="Total", Level2="Place", MeasurementType="Percent", IndicatorTotalId=""),
            dict(IndicatorId="P1", IndicatorType="I", Label="Place: Home", Level2="Place", MeasurementType="Percent", IndicatorTotalId="TOT"),
            dict(IndicatorId="P2", IndicatorType="I", Label="Place: Facility", Level2="Place", MeasurementType="Percent", IndicatorTotalId="TOT"),
            dict(IndicatorId="P3", IndicatorType="I", Label="Place: Public", Level2="Place", MeasurementType="Percent", IndicatorTotalId="TOT"),
            dict(IndicatorId="P4", IndicatorType="I", Label="Place: Private", Level2="Place", MeasurementType="Percent", IndicatorTotalId="TOT"),
            dict(IndicatorId="PM", IndicatorType="S", Label="Place: Missing", Level2="Place", MeasurementType="Percent", IndicatorTotalId="TOT"),
        ])

    def test_family_and_C1(self):
        rows = []
        # facility (P2) is a subtotal of public + private: must be dropped by resolve_families
        for k in range(12):
            s = f"S{k}"
            rows += [row(IndicatorId="P1", SurveyId=s, Value=40.0), row(IndicatorId="P2", SurveyId=s, Value=59.0),
                     row(IndicatorId="P3", SurveyId=s, Value=30.0 + k), row(IndicatorId="P4", SurveyId=s, Value=29.0 - k),
                     row(IndicatorId="PM", SurveyId=s, Value=1.0)]
        rows += [row(IndicatorId="P1", SurveyId="BAD", Value=60.0), row(IndicatorId="P2", SurveyId="BAD", Value=59.0),
                 row(IndicatorId="P3", SurveyId="BAD", Value=30.0), row(IndicatorId="P4", SurveyId="BAD", Value=29.0),
                 row(IndicatorId="PM", SurveyId="BAD", Value=1.0)]
        df = frame(rows)
        fam = rc.build_families(self.ind)
        self.assertEqual(set(fam.IndicatorId), {"P1", "P2", "P3", "P4", "PM"})
        fr = rc.resolve_families(df, fam)
        self.assertEqual(fr.status.iloc[0], "used")
        self.assertIn("P2", fr.dropped.iloc[0])
        f, n = rc.check_C1(df, fr)
        self.assertEqual(list(f.survey), ["BAD"])
        self.assertEqual(n, 13)

    def test_C2_C3(self):
        df = frame([row(IndicatorId="SEV", Value=5.0), row(IndicatorId="ANY", Value=20.0),
                    row(IndicatorId="SEV", Value=21.0, SurveyId="BB"), row(IndicatorId="ANY", Value=20.0, SurveyId="BB"),
                    row(IndicatorId="SEV", Value=20.1, SurveyId="CC"), row(IndicatorId="ANY", Value=20.0, SurveyId="CC")])
        pairs = pd.DataFrame([dict(subset_id="SEV", superset_id="ANY", rationale="r")])
        f, n = rc.check_C2(df, pairs)
        self.assertEqual(list(f.survey), ["BB"])
        comps = pd.DataFrame([dict(a_id="SEV", b_id="ANY", rationale="r")])
        df2 = frame([row(IndicatorId="SEV", Value=60.0), row(IndicatorId="ANY", Value=40.1),
                     row(IndicatorId="SEV", Value=60.0, SurveyId="BB"), row(IndicatorId="ANY", Value=41.0, SurveyId="BB")])
        f, n = rc.check_C3(df2, comps)
        self.assertEqual(list(f.survey), ["BB"])


class TestD(unittest.TestCase):
    def test_D1(self):
        rows = []
        for c in "ABCDEFG":
            for y, v in [(2000, 30.0), (2005, 31.0), (2010, 32.0)]:
                rows.append(row(SurveyId=f"{c}{c}{y}DHS", SurveyYear=y, IsTotal=1, Value=v, IndicatorId="Z"))
        rows.append(row(SurveyId="ZZ2000DHS", SurveyYear=2000, IsTotal=1, Value=30.0, IndicatorId="Z"))
        rows.append(row(SurveyId="ZZ2005DHS", SurveyYear=2005, IsTotal=1, Value=3.1, IndicatorId="Z"))
        f = rc.check_D1(frame(rows), pd.DataFrame(columns=["SurveyId", "SurveyYear"]))
        self.assertEqual(list(f.survey), ["ZZ2000DHS -> ZZ2005DHS"])

    def test_D2(self):
        rows = []
        labs = [f"L{i}" for i in range(12)]
        for s in ["AA", "BB", "CC"]:
            for i, l in enumerate(labs):
                v = 10.0 + i if s != "CC" else 11.0 + i
                rows.append(row(SurveyId=s, CharacteristicCategory="Cat", CharacteristicLabel=l, Value=v))
        f = rc.check_D2(frame(rows))
        self.assertEqual(list(f.survey), ["AA = BB"])


class TestAnnotate(unittest.TestCase):
    def test_mmr_caveat(self):
        fl = pd.DataFrame([dict(check="B3", **{"class": "LIKELY ERROR"}, class_final="LIKELY ERROR", posthoc_check=False, ids="1",
                                survey="S", indicator="MM_X", characteristic="Residence", values="",
                                evidence="", magnitude=1.0, posthoc_note="")])
        ind = pd.DataFrame([dict(IndicatorId="MM_X", Level1="Adult and Maternal Mortality", Label="x")])
        out = rc.annotate(fl, None, ind, None)
        self.assertEqual(out.class_final.iloc[0], "ANOMALY")
        self.assertEqual(out["class"].iloc[0], "LIKELY ERROR")

    def test_age_range_caveat(self):
        parts = pd.DataFrame([dict(partition_id="age", category="Age", labels="15-29|30-49", optional_labels="", shortfall_caveat="age_range")])
        parts["req"] = parts.labels.str.split("|"); parts["opt"] = [[]]
        rows = survey((35.0, 500, 500), {"15-29": (20.0, 100, 100), "30-49": (40.0, 300, 300)}, cat="Age")
        B1, *_ = rc.check_B(frame(rows), parts)
        self.assertEqual(list(B1.class_final), ["ANOMALY"])
        self.assertIn("15-49", B1.posthoc_note.iloc[0])


    def test_age_range_verified(self):
        parts = pd.DataFrame([dict(partition_id="age", category="Age", labels="15-19|20-24|25-49", optional_labels="", shortfall_caveat="age_range")])
        parts["req"] = parts.labels.str.split("|"); parts["opt"] = [[]]
        # Total covers 20-49 only (N = 200 + 300); subgroups include 15-19 -> over-sum, verified range
        rows = survey((35.0, 500, 500), {"15-19": (5.0, 100, 100), "20-24": (20.0, 200, 200), "25-49": (40.0, 300, 300)}, cat="Age")
        B1, *_ = rc.check_B(frame(rows), parts)
        self.assertEqual(list(B1.class_final), ["ANOMALY"])
        self.assertIn("20-49", B1.posthoc_note.iloc[0])

    def test_wide_age_survey(self):
        rc.SURVEY_AGE["MM2000DHS"] = (49, 59)
        rows = survey((35.0, 500, 500), {"Urban": (20.0, 100, 100), "Rural": (40.0, 300, 300)}, ind="XX_YYYY_M_ZZZ", sid="MM2000DHS")
        B1, *_ = rc.check_B(frame(rows), PARTS)
        self.assertEqual(list(B1.class_final), ["ANOMALY"])
        rows = survey((35.0, 500, 500), {"Urban": (20.0, 100, 100), "Rural": (40.0, 300, 300)}, ind="XX_YYYY_W_ZZZ", sid="MM2000DHS")
        B1, *_ = rc.check_B(frame(rows), PARTS)
        self.assertEqual(list(B1.class_final), ["ERROR"])

    def test_a2_zscore(self):
        fl = rc.check_A2(frame([row(IndicatorId="Z", MeasurementType="Mean", Value=-1.2), row(IndicatorId="Q", MeasurementType="Mean", Value=-3)]))
        ind = pd.DataFrame([dict(IndicatorId="Z", Level1="", Label="Mean height for age", Definition="Mean height for age z-score"),
                            dict(IndicatorId="Q", Level1="", Label="Mean duration", Definition="minutes")])
        out = rc.annotate(fl, None, ind, None)
        self.assertEqual(dict(zip(out.indicator, out.class_final)), {"Z": "ANOMALY", "Q": "ERROR"})


class TestX1(unittest.TestCase):
    def test_duplicates(self):
        df = frame([row(DataId=1, Value=5.0), row(DataId=2, Value=5.0),
                    row(DataId=3, Value=5.0, SurveyId="BB"), row(DataId=4, Value=6.0, SurveyId="BB"),
                    row(DataId=5, Value=1.0, SurveyId="CC")])
        df["CharacteristicId"] = 1
        f, d = rc.check_X1(df)
        self.assertEqual(dict(zip(f.survey, f.class_final)), {"AA2000DHS": "ANOMALY", "BB": "ERROR"})
        self.assertEqual(sorted(d.DataId), [1, 5])  # conflicting survey x indicator excluded downstream

    def test_X2(self):
        ind = pd.DataFrame([dict(IndicatorId="A", Label="a"), dict(IndicatorId="A", Label="b"),
                            dict(IndicatorId="B", Label="b"), dict(IndicatorId="C", Label="c"), dict(IndicatorId="C", Label="c")])
        f = rc.check_X2(ind)
        self.assertEqual(dict(zip(f.indicator, f.class_final)), {"A": "ERROR", "C": "ANOMALY"})


if __name__ == "__main__":
    unittest.main()
