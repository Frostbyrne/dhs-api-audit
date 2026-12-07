import pandas as pd
f=pd.read_parquet('../out/flags.parquet')
f['flag_idx']=f.index
SEED=20261207
parts=[]
err=f[f.class_final.isin(['ERROR','LIKELY ERROR'])]
for c,n in [('A2',40),('B1',40),('B1w',40),('B2',40),('B3',40),('C1',40),('C2',40),('C3',40),('X1',15),('X2',15)]:
    g=err[err.check==c]; parts.append(g.sample(min(n,len(g)),random_state=SEED).assign(stratum=c+':'+'final_error'))
for c in ['D1','D2']:
    g=f[f.check==c]; parts.append(g.sample(10,random_state=SEED).assign(stratum=c+':anomaly'))
# also X1 anomaly 15 (post-hoc check) and X2 anomaly (all 8)
for c,n in [('X1',15),('X2',8)]:
    g=f[(f.check==c)&(f.class_final=='ANOMALY')]; parts.append(g.sample(min(n,len(g)),random_state=SEED).assign(stratum=c+':anomaly'))
s=pd.concat(parts)
s.to_parquet('sample.parquet'); print(s.stratum.value_counts())
