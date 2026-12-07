import pandas as pd, numpy as np
from lib import local
s=pd.read_parquet('sample.parquet'); L=pd.read_parquet('live_sample.parquet')
L['key']=list(zip(L.Breakdown,L.DataId.astype('Int64')))
C=['Value','DenominatorWeighted','DenominatorUnweighted']
lv={k:tuple(v) for k,v in zip(L.key, L[C].values)}
out={}
need=s[s.survey!='(catalogue)']
inds=set(); 
for i in need.indicator: inds.update(i.replace(' <= ',',').replace(' + ',',').split(','))
fam=pd.read_csv('../checks/distribution_families.csv').set_index('family')
for i in need[need.check=='C1'].indicator: inds.update(fam.loc[i,'members'].split('|'))
svs=set()
for x in need.survey: svs.update(p.strip() for p in x.replace('->','=').split('='))
loc=local([i for i in inds if '|' not in i], list(svs), cols=['Breakdown','DataId','Value','DenominatorWeighted','DenominatorUnweighted'])
loc['key']=list(zip(loc.Breakdown,loc.DataId.astype('Int64')))
lc={k:tuple(v) for k,v in zip(loc.key, loc[C].values)}
for k,r in need.iterrows():
    ids=[int(x) for x in str(r.ids).split(',') if x.strip().lstrip('-').isdigit()]
    keys=[('national',-x) if x<0 else ('background',x) for x in ids]
    ok=[];miss=0
    for kk in keys:
        if kk not in lv or kk not in lc: miss+=1; continue
        a=lv[kk]; b=lc[kk]
        ok.append(all((pd.isna(x) and pd.isna(y)) or (not pd.isna(x) and not pd.isna(y) and abs(float(x)-float(y))<1e-9) for x,y in zip(a,b)))
    out[k]=('confirmed' if ok and all(ok) and miss==0 else ('changed' if ok and not all(ok) else f'partial({len(ok)}/{len(keys)})'))
pd.Series(out,name='live').to_csv('livecheck.csv'); print(pd.Series(out).value_counts())
