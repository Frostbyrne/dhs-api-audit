import pandas as pd
pd.set_option('display.width',300); pd.set_option('display.max_colwidth',200); pd.set_option('display.max_rows',500)
L=pd.read_parquet('live_sample.parquet')
s=pd.read_parquet('sample.parquet'); s=s[s.check=='C1']
fam=pd.read_csv('../checks/distribution_families.csv').set_index('family')
for k,r in s.iterrows():
    mem=fam.loc[r.indicator,'members'].split('|'); drop=str(fam.loc[r.indicator,'dropped'])
    cat,lab=r.characteristic.split(': ',1)
    d=L[(L.SurveyId==r.survey)&L.IndicatorId.isin(mem)&(L.CharacteristicCategory==cat)&(L.CharacteristicLabel==lab)]
    vals=' '.join(f"{i[-3:]}={v:g}({p})" for i,v,p in zip(d.IndicatorId,d.Value,d.IsPreferred))
    nws=sorted(set(d.DenominatorWeighted.dropna()))
    print(f"{k} {r.survey} {r.indicator[:14]} [{r.characteristic[:40]}] {r['values']} | {vals} | Nw={nws} | dropped={drop}")
