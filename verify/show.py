import sys, pandas as pd
pd.set_option('display.width',250); pd.set_option('display.max_rows',400); pd.set_option('display.max_colwidth',50)
L=pd.read_parquet('live_sample.parquet')
def show(ind, sv, cats=None, extra=False):
    d=L[(L.IndicatorId.isin(ind.split(',')))&(L.SurveyId==sv)]
    if d.empty:
        from lib import live, clean; d=clean(live(ind,sv))
    if cats: d=d[d.CharacteristicCategory.str.contains(cats,regex=True)]
    cols=['IndicatorId','CharacteristicCategory','CharacteristicLabel','Value','DenominatorWeighted','DenominatorUnweighted','IsPreferred','ByVariableLabel','Breakdown']
    if extra: cols+=['DataId','CharacteristicId','Indicator']
    print(d[cols].drop_duplicates().to_string())
if __name__=='__main__':
    show(sys.argv[1],sys.argv[2], sys.argv[3] if len(sys.argv)>3 else None, len(sys.argv)>4)
