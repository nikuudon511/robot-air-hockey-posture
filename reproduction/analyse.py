"""No simulator required. Every row of a paired comparison is a distinct serve."""
from pathlib import Path
import numpy as np,pandas as pd, json
from scipy.stats import binomtest
from scipy.linalg import null_space
out=Path('results')
out.mkdir(exist_ok=True)
def read(name):return pd.read_csv('data/'+name+'.csv',float_precision='round_trip')
def ci(k,n):
    # Simultaneously cover the two discordant probabilities by the union bound.
    return binomtest(k,n).proportion_ci(confidence_level=.975,method='exact')
test=[]; audit=[]; rows=[]
for tag,seed,N in [('paired',20261213,22),('20261214',20261214,11)]:
    rng=np.random.default_rng(seed)
    values=np.array([[rng.uniform(-.18,.18),rng.uniform(2.7,3.3),rng.uniform(-.42,.42)] for _ in range(300)])
    sample={}
    for path in sorted(Path('data').glob(tag+'_*.csv')):
        b=read(path.stem).sort_values('serve')
        assert len(b)==300 and np.array_equal(b.serve,np.arange(300))
        assert np.allclose(b[['y0','u','target']],values,rtol=0,atol=2e-15)
        assert not ((b.hit_ms==0)&(b.returned>0)).any()
        assert (b.j1+b.j2==b.scaled_ms).all()
        mm=int(b.mm.iloc[0]); sample[mm]=b.returned.to_numpy()
        d=pd.read_csv('audit/'+path.name)
        assert np.allclose(d[b.columns],b,equal_nan=True,atol=1e-6)
        audit.append(d.assign(cohort=tag))
        rows.append(dict(cohort=tag,mm=mm,contacts=(b.hit_ms>0).sum(),returns=b.returned.sum(),j1=b.j1.mean(),j2=b.j2.mean(),j1_cases=(b.j1>0).sum(),joint2_Nm=b.tau2.mean(),pre30=b.prior_mm.mean(),gap=b.gap_mm.mean(),time=b.effective_ms.mean()))
    assert len(sample)==N
    a,b=sample[0],sample[40];n=len(a)
    w=pd.DataFrame({'serve':np.arange(n),'baseline':a,'plus40':b,'change':b-a})
    w.to_csv(out/(tag+'_pairs.csv'),index=False)
    gain=(b>a).sum();loss=(b<a).sum()
    c1,c2=ci(gain,n),ci(loss,n)
    lo,hi=100*(c1.low-c2.high),100*(c1.high-c2.low)
    p=binomtest(gain,gain+loss,p=.5,alternative='two-sided').pvalue if gain+loss else 1.
    test.append(dict(set_id=tag,n=n,both=(a*b).sum(),base_only=loss,plus_only=gain,neither=((1-a)*(1-b)).sum(),base_returns=a.sum(),new_returns=b.sum(),difference_pp=100*(gain-loss)/n,low_pp=lo,high_pp=hi,exact_two_sided_p=p,relative_failure_reduction=1-(n-b.sum())/(n-a.sum())))
    if tag=='paired': gained=w.loc[w.change==1,'serve']
table=pd.DataFrame(test);print(table.to_string(index=False));table.to_csv(out/'paired_statistics.csv',index=False)
pd.DataFrame(rows).sort_values(['cohort','mm']).to_csv(out/'posture.csv',index=False)
q=pd.concat(audit)
assert len(q)==9900 and q.command_fraction.max()<.970000001 and q.applied_fraction.max()<.990000001
assert q.angle_ratio.max()<1 and q.speed_ratio.max()<1
q['cap_used']=(q.torque_limited_ms>0).astype(int)
cols={'cap_used':'sum','torque_limited_ms':'mean','torque_to_hit_ms':'mean','applied_fraction':'max','command_fraction':'max','angle_ratio':'max','speed_ratio':'max'}
q.groupby(['cohort','mm']).agg(cols).to_csv(out/'limits.csv')
print(q.agg(cols).to_string())
print(q.query("cohort=='paired' and mm in (0,40,160,200,280,360,396)").groupby("mm").agg(cols).round(5).to_string())
g=read("contacts").query("offset_mm in (0,40)").copy()
g['dx_mm']=(g.px-g.mx)*1000;g['dy_mm']=(g.py-g.my)*1000;g['dt_ms']=g.contact_ms-g.deadline_ms
g['abs_vy_m']=abs(g.vy_m);g['dvx']=g.vx_out-g.vx_in
assert np.allclose(abs(g.dy_mm),g.gap_y_mm)
for mm,c in g.groupby('offset_mm'):
    raw=read('paired_'+str(mm)).sort_values('serve')
    assert np.allclose(c.sort_values('serve')[['serve','contact_ms','returned','gap_y_mm']],raw[['serve','hit_ms','returned','gap_mm']])
fields='dx_mm gap_y_mm abs_n_deg vx_m abs_vy_m vx_in vx_out dvx contact_ms dt_ms closing bursts'.split()
r=g[g.serve.isin(gained)]
r[['serve','offset_mm','target','returned','mx','my','px','py','dy_mm','n_deg','vy_m','vy_in','vy_out','sep_ms']+fields].sort_values(['serve','offset_mm']).to_csv(out/'gained_contacts.csv',index=False)
compare=[]
for label,frame in [('all',g),('gained',r)]:
    for key in fields:
        x=frame.pivot(index='serve',columns='offset_mm',values=key);diff=x[40]-x[0]
        compare.append(dict(group=label,variable=key,baseline=x[0].mean(),plus40=x[40].mean(),increased=(diff>0).sum(),decreased=(diff<0).sum(),change=diff.mean()))
    print(label,frame.groupby('offset_mm').vx_out.agg(lambda x:(x<0).sum()).to_dict())
df=pd.DataFrame(compare);df.to_csv(out/'contact_summary.csv',index=False);print(df.round(4).to_string(index=False))
p=read('pacing');w=p.pivot(index='serve',columns='mode',values='returned')
assert np.array_equal(w.base,read('paired_0').returned) and np.array_equal(w.normal,read('paired_40').returned)
assert p.groupby('serve')[['y0','u','target']].nunique().eq(1).all().all()
print('additional gain retained', w.loc[gained,'restricted'].sum(),'lost from baseline',sum(w.base>w.restricted))
w.to_csv(out/'intervention_pairs.csv')
p.groupby('mode').agg({'returned':'sum','hit':'sum','abs_y_error_mm':'mean','gap':'mean','speed_ratio':'max','angle_ratio':'max'}).to_csv(out/'intervention.csv')
pilot=read("forward_trials");assert len(pilot)==108*11*2
rng=np.random.default_rng(20261212)
v=[]
for i in range(18):
    y=rng.uniform(-.18,.18)
    for u in (1.5,2.25,3.):
        for sign in (-1,1):v.append([sign*y,u,sign*(i+.5)*.42/18])
for _,b in pilot.groupby(['offset_mm','wait_ms']):assert np.allclose(b[['y0','u','target']],v)
pilot.groupby(['wait_ms','offset_mm','u'])[['hit','returned','flag']].sum().to_csv(out/'pilot.csv')
f=read('forward_matches');assert len(f)==168 and f.seed.nunique()==24 and (f.end=='goal').sum()==8 and f.groupby('seed').size().eq(7).all()
assert set(f.left)==set(f.right)=={'S0','F40','F80','F160'}
h=read('forward_geometry').set_index('offset_mm')
a=json.loads(Path('data/coefficients.json').read_text())
for mm in [0,40,160,200,280,340,360,396]:
    k=a[str(mm)];A=np.array(k['A']);G=np.array(k['G'])
    B=A[:2]@null_space(A[2:]);rho=np.diag(np.linalg.inv(B@B.T))**-.5
    assert np.linalg.matrix_rank(A)==5 and np.allclose(G,A.T@np.linalg.solve(A@A.T+.001*np.eye(5),np.eye(5))[:,:2])
    if mm in h.index:assert np.allclose(rho,h.loc[mm,['forward','lateral']])
    print(mm,'q6, radii, r2 at 1, r1 at 1.72, lateral J1 and J3+5',np.round([np.degrees(k['q'][5]),*rho,G[1,0],G[0,1]*1.72,A[1,0]*G[0,1],(A[1]*G[:,1])[[2,4]].sum()],5))
print('All stored-data comparisons passed.')
