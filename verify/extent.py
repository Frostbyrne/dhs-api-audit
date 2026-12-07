import pandas as pd, pyarrow.parquet as pq, numpy as np
P='../data/dhs.parquet'
cols=['SurveyId','IndicatorId','CharacteristicCategory','CharacteristicLabel','Value','DenominatorWeighted','DenominatorUnweighted','IsPreferred','ByVariableLabel']
out={}
# RC09: Age5 15-19 Nu equals Age10 20-29 Nu (and != Age10 15-19)
d=pq.read_table(P,columns=cols,filters=[('CharacteristicLabel','in',['15-19','20-29']),('CharacteristicCategory','in',['Age (5-year groups)','Age (10-year groups)'])]).to_pandas()
d['k']=d.CharacteristicCategory.map({'Age (5-year groups)':'5-','Age (10-year groups)':'10-'})+d.CharacteristicLabel
p=d.pivot_table(index=['SurveyId','IndicatorId','ByVariableLabel'],columns='k',values='DenominatorUnweighted',aggfunc='first').dropna()
m=p[(p['5-15-19']==p['10-20-29'])&(p['5-15-19']!=p['10-15-19'])].reset_index()
out['RC09']=(len(m), m.SurveyId.nunique(), m.IndicatorId.nunique(), m.IndicatorId.str[:7].value_counts().head(5).to_dict())
# RC02: negative relative errors anywhere
d=pq.read_table(P,columns=cols,filters=[('IndicatorType','=','E')] if False else None).schema
r=pq.read_table(P,columns=cols+['IndicatorType'],filters=[('IndicatorType','in',['E'])]).to_pandas()
neg=r[r.Value<0]
out['RC02']=(len(neg),neg.SurveyId.nunique(),neg.IndicatorId.value_counts().to_dict())
# RC01: composite knowledge > 'any method' for same cell
k=pq.read_table(P,columns=cols,filters=[('IndicatorId','in',[f'FP_KMT{g}_{s}_{x}' for g in 'AMU' for s in 'WM' for x in ['ANY','INJ','OMD','OTR','FCN','OTM','TRA']])]).to_pandas()
k['grp']=k.IndicatorId.str[:9]; k['m']=k.IndicatorId.str[-3:]
kk=k.pivot_table(index=['SurveyId','grp','CharacteristicCategory','CharacteristicLabel','IsPreferred'],columns='m',values='Value',aggfunc='first')
bad=[]
for c in ['INJ','OMD','OTR','FCN']:
    if c in kk: 
        b=kk[kk[c]>kk['ANY']+0.15]; bad.append(b.assign(comp=c))
b=pd.concat(bad).reset_index()
out['RC01']=(len(b), b.SurveyId.nunique(), (b.SurveyId+':'+b.grp+'_'+b.comp).nunique(), b.groupby('comp').SurveyId.unique().apply(list).to_dict())
# RC07: household (H) indicators whose Total Nw equals the de jure population Nw of the matching P indicator
t=pq.read_table(P,columns=cols,filters=[('CharacteristicCategory','=','Total')]).to_pandas()
t=t[t.IndicatorId.str.match(r'^(HC|WS)_[A-Z]{4}_[HP]_')]
t['base']=t.IndicatorId.str[:7]+t.IndicatorId.str[9:]; t['hp']=t.IndicatorId.str[8]
tt=t[t.IsPreferred==1].pivot_table(index=['SurveyId','base'],columns='hp',values='DenominatorWeighted',aggfunc='first').dropna()
x=tt[(tt.H==tt.P)&(~tt.index.get_level_values('base').str.endswith(('NUM','UNW')))].reset_index()
# exclude cases where H and P genuinely equal? H households < P persons always
out['RC07_HC']=(len(x), x.SurveyId.nunique(), x.base.str[:7].value_counts().head(8).to_dict())
fg=t  # FGM handled separately
f=pq.read_table(P,columns=cols,filters=[('IndicatorId','in',['FG_PFCG_C_GC4','FG_PFCG_C_NM4'])]).to_pandas()
f=f[(f.CharacteristicCategory=='Total')&(f.IsPreferred==1)].pivot_table(index='SurveyId',columns='IndicatorId',values=['Value','DenominatorWeighted'],aggfunc='first')
out['RC07_FG']=(len(f), int(((f[('DenominatorWeighted','FG_PFCG_C_GC4')]-f[('Value','FG_PFCG_C_NM4')]).abs()>5).sum()))
# RC08: SV_RESI *_INT subgroup rows =100 while Total<99
s=pq.read_table(P,columns=cols,filters=[('IndicatorId','in',['SV_RESI_M_INT','SV_RESI_W_INT'])]).to_pandas()
tot=s[s.CharacteristicCategory=='Total'].set_index(['SurveyId','IndicatorId']).Value
s=s[s.CharacteristicCategory!='Total']; s['tot']=[tot.get((a,b),np.nan) for a,b in zip(s.SurveyId,s.IndicatorId)]
h=s[(s.Value==100)&(s.tot<99)]
out['RC08']=(len(h), h.SurveyId.nunique(), sorted(h.SurveyId.unique()), h.IndicatorId.value_counts().to_dict(), h.CharacteristicCategory.value_counts().to_dict())
for k_,v in out.items(): print(k_, v)
