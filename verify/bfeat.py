import pandas as pd, numpy as np
pd.set_option('display.width',300); pd.set_option('display.max_colwidth',60); pd.set_option('display.max_rows',500)
L=pd.read_parquet('live_sample.parquet')
s=pd.read_parquet('sample.parquet')
sv=pd.read_csv('../data/surveys.csv').set_index('SurveyId')
ind=pd.read_csv('../data/indicators.csv').drop_duplicates('IndicatorId').set_index('IndicatorId')
P=pd.read_csv('../checks/partitions.csv').set_index('partition_id')
rows=[]
for k,r in s[s.check.isin(['B1','B1w','B2','B3'])].iterrows():
    part=r.evidence.split('partition ')[1].split(' ')[0]
    cat=P.loc[part,'category']; labs=P.loc[part,'labels'].split('|')
    d=L[(L.IndicatorId==r.indicator)&(L.SurveyId==r.survey)&(L.IsPreferred==1)]
    sub=d[(d.CharacteristicCategory==cat)&d.CharacteristicLabel.isin(labs)]
    tot=d[d.CharacteristicCategory.str.startswith('Total')]
    totstr=';'.join(f"{a}:{v:g}/{w:g}/{u:g}" for a,v,w,u in zip(tot.CharacteristicLabel,tot.Value,tot.DenominatorWeighted.fillna(-1),tot.DenominatorUnweighted.fillna(-1)))
    substr=';'.join(f"{l}:{v:g}/{w:g}/{u:g}" for l,v,w,u in zip(sub.CharacteristicLabel,sub.Value,sub.DenominatorWeighted.fillna(-1),sub.DenominatorUnweighted.fillna(-1)))
    rows.append(dict(k=k,chk=r.check,sv=r.survey,ind=r.indicator,typ=ind.IndicatorType.get(r.indicator),part=part,
        em='EM' if 'Ever' in str(sv.UniverseOfWomen.get(r.survey)) else '',mx=f"{sv.MaxAgeWomen.get(r.survey)}/{sv.MaxAgeMen.get(r.survey)}",
        sumNw=sub.DenominatorWeighted.sum(),sumNu=sub.DenominatorUnweighted.sum(),tot=totstr,sub=substr,ev=r['values']))
F=pd.DataFrame(rows); F.to_csv('bfeat.csv',index=False)
for c in ['B1','B1w','B2','B3']:
    print(F[F.chk==c][['k','sv','ind','typ','part','em','mx','sumNw','sumNu','tot','ev']].to_string())
