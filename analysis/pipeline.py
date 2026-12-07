from pathlib import Path
import time,json
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import plotly.graph_objects as go
ROOT=Path(__file__).resolve().parents[1]
GRID=np.arange(0,61,5)
def load(folder):
    s=pd.read_csv(folder/'subject-info.csv'); m=pd.read_csv(folder/'test_measure.csv')
    for d,cols in [(s,['Age','ID','ID_test']),(m,['time','Speed','HR','ID','ID_test'])]:
        if not set(cols)<=set(d): raise ValueError('Missing required columns: '+str(set(cols)-set(d)))
    return s,m
def standardize(s,m):
    log={'source_tests':len(s),'source_rows':len(m)}
    for name,d,cols in [('subject',s,['Age','ID']),('measure',m,['time','Speed','HR','ID'])]:
        for c in cols:
            old=d[c]; new=pd.to_numeric(old,errors='coerce'); log[name+'_'+c+'_conversion_failures']=int((old.notna()&new.isna()).sum()); d[c]=new
    return log
def select(s,m,log):
    s=s[s.Age.between(20,30,inclusive='left')].copy(); log['age_eligible_tests']=len(s)
    m=m[m.ID_test.isin(s.ID_test)].copy(); log['selected_measurements']=len(m)
    return s,m
def clean(s,m,log):
    log['duplicate_rows']=int(m.duplicated().sum()); m=m.drop_duplicates(); cols=['time','Speed','HR','ID','ID_test']; log['missing_rows']=int(m[cols].isna().any(axis=1).sum()); m=m.dropna(subset=cols)
    valid=(m.time>=0)&(m.Speed>=0)&(m.HR>0)&np.isfinite(m[cols[:-1]]).all(axis=1); log['invalid_rows']=int((~valid).sum()); m=m[valid]; log['clean_measurements']=len(m)
    rows=[]; rejected=0
    for test,g in m.groupby('ID_test'):
        meta=s[s.ID_test==test]
        if len(meta)!=1 or g.ID.nunique()!=1 or g.ID.iloc[0]!=meta.ID.iloc[0]: rejected+=1; continue
        g=g.groupby('time',as_index=False).agg({'Speed':'max','HR':'mean'}).sort_values('time'); t=g.time.to_numpy(); v=g.Speed.to_numpy(); h=g.HR.to_numpy(); above=np.flatnonzero(v>5)
        if not len(above) or above[-1]+1>=len(t): rejected+=1; continue
        j=above[-1]+1; rel=t[j:]-t[j]
        if not np.all(v[j:]==5) or rel[-1]<60 or t[j]-t[j-1]>10 or np.max(np.diff(rel[rel<=65]),initial=0)>10: rejected+=1; continue
        if np.max(np.diff(rel[:np.searchsorted(rel,60)+1]),initial=0)>10: rejected+=1; continue
        curve=np.interp(GRID,rel,h[j:]); age=float(meta.Age.iloc[0]); rows.append({'ID':meta.ID.iloc[0],'ID_test':test,'Age':age,'group':'20-24' if age<25 else '25-29','HR0':curve[0],'HRR60':curve[0]-curve[-1],**{f'HR_{k}':x for k,x in zip(GRID,curve)}})
    d=pd.DataFrame(rows); log['rejected_tests']=int(len(s)-len(d));
    if d.empty: raise ValueError('No eligible recovery tests')
    d=d.sort_values('ID_test').drop_duplicates('ID'); log['final_participants']=len(d); log['repeat_tests_excluded']=len(s)-log['rejected_tests']-len(d)
    return d
def stats(d):
    result=[]
    for group,g in [('All',d),*d.groupby('group')]:
        if len(g)<2: raise ValueError('Insufficient group observations')
        for c in ['HR0','HRR60']:
            x=g[c].to_numpy(); q1,q3=np.percentile(x,[25,75]); sd=np.std(x,ddof=1); z=x-np.mean(x); moment=np.mean(z*z); result.append(dict(group=group,variable=c,n=len(x),mean=np.mean(x),median=np.median(x),sd=sd,variance=sd**2,skew=np.mean(z**3)/moment**1.5 if moment else None,iqr=q3-q1,outliers=int(((x<q1-1.5*(q3-q1))|(x>q3+1.5*(q3-q1))).sum())))
    if d[['HR0','HRR60']].std().min()==0: raise ValueError('Constant variable: Pearson undefined')
    return result,float(np.corrcoef(d.HR0,d.HRR60)[0,1])
def visualize(d,out):
    for name in ['static','animations','tables']: (out/name).mkdir(parents=True,exist_ok=True)
    for name in ['histogram','boxplot','scatter']:
        fig,ax=plt.subplots(figsize=(7,4));
        if name=='histogram': ax.hist(d.HRR60,bins=18); ax.set(xlabel='60-second reduction (bpm)',ylabel='Participants')
        elif name=='boxplot': ax.boxplot([g.HRR60 for _,g in d.groupby('group')],tick_labels=list(d.groupby('group').groups)); ax.set(xlabel='Age group (years)',ylabel='60-second reduction (bpm)')
        else: ax.scatter(d.HR0,d.HRR60,alpha=.55); ax.set(xlabel='Recovery onset HR (bpm)',ylabel='60-second reduction (bpm)')
        ax.set_title(name.title()+' | BIO-01'); fig.tight_layout(); fig.savefig(out/'static'/f'{name}.png',dpi=160); plt.close(fig)
    groups=list(d.groupby('group')); curves=[g[[f'HR_{k}' for k in GRID]].mean().to_numpy() for _,g in groups]
    for name in ['recovery','reduction']:
        def traces(i):
            if name=='recovery': return [go.Scatter(x=GRID[:i+1],y=c[:i+1],name=n,mode='lines+markers') for (n,_),c in zip(groups,curves)]
            return [go.Bar(x=[n for n,_ in groups],y=[float(c[0]-c[i]) for c in curves])]
        f=go.Figure(data=traces(0),frames=[go.Frame(data=traces(i),name=str(k),layout=go.Layout(title=f'{name.title()} at {k} s')) for i,k in enumerate(GRID)])
        f.update_layout(title=name.title()+' at 0 s',yaxis=dict(title='Heart rate (bpm)' if name=='recovery' else 'Reduction (bpm)',range=[0,220] if name=='recovery' else [-10,100]),xaxis=dict(title='Elapsed recovery (s)',range=[0,60]) if name=='recovery' else dict(title='Age group (years)'),updatemenus=[dict(type='buttons',buttons=[dict(label='Play',method='animate',args=[None,{'frame':{'duration':500,'redraw':True},'fromcurrent':True}]),dict(label='Pause',method='animate',args=[[None],{'mode':'immediate','frame':{'duration':0}}])])]); f.write_html(out/'animations'/f'{name}.html',include_plotlyjs=True)
    return curves
def run(folder=ROOT/'data',out=ROOT/'outputs'):
    start=time.perf_counter(); s,m=load(folder); log=standardize(s,m); s,m=select(s,m,log); d=clean(s,m,log); results,r=stats(d); curves=visualize(d,out); d.drop(columns=['ID','ID_test']).to_csv(out/'tables'/'cleaned.csv',index=False); pd.DataFrame(results).to_csv(out/'tables'/'statistics.csv',index=False); payload=dict(cleaning=log,statistics=results,pearson=r,seconds=time.perf_counter()-start,curves=[c.tolist() for c in curves]); (out/'tables'/'summary.json').write_text(json.dumps(payload,indent=2)); return payload
if __name__=='__main__': print(run())
