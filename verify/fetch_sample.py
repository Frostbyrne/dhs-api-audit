import pandas as pd, re
from concurrent.futures import ThreadPoolExecutor
from lib import live
s=pd.read_parquet('sample.parquet')
fam=pd.read_csv('../checks/distribution_families.csv').set_index('family')
def inds(r):
    i=r.indicator
    if r.check=='C1': return fam.loc[i,'members'].split('|')
    if ' <= ' in i: return i.split(' <= ')
    if ' + ' in i: return i.split(' + ')
    return [i]
jobs=set()
for _,r in s.iterrows():
    if r.survey=='(catalogue)': continue
    svs=r.survey.split(' -> ') if '->' in r.survey else r.survey.split(' = ')
    for sv in svs:
        jobs.add((','.join(inds(r)),sv.strip()))
print(len(jobs))
def run(j):
    d=live(j[0],j[1]); d['job_inds']=j[0]; return d
with ThreadPoolExecutor(3) as ex: res=list(ex.map(run,sorted(jobs)))
from lib import clean
out=clean(pd.concat(res,ignore_index=True))
out.to_parquet('live_sample.parquet'); print(out.shape)
