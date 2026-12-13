"""Recompute the aggregate table and Fig. 6 from the saved simulation logs."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,pandas as pd,glob,json
from pathlib import Path
src=json.loads(Path('data/coefficients.json').read_text())
out=[]
for tag in ['paired','20261214']:
    group=pd.concat([pd.read_csv(x) for x in glob.glob('data/'+tag+'_*.csv')])
    assert len(group)==(6600 if tag=='paired' else 3300)
    assert group.groupby('mm').size().eq(300).all()
    assert group.groupby('serve')[['u','y0','target']].nunique().eq(1).all().all()
    assert group.speed_ratio.max()<1 and group.angle_ratio.max()<1
    assert (group.j1+group.j2==group.scaled_ms).all()
    if tag=='paired':
        orig=pd.read_csv('data/contacts.csv')
        for mm,b in orig.groupby('offset_mm'):
            c=group[group.mm==mm].sort_values('serve')
            for i,j in [('returned','returned'),('sat_ms','scaled_ms'),('contact_ms','hit_ms')]:
                assert (b.sort_values('serve')[i].values==c[j].values).all()
    z=group.pivot(index='serve',columns='mm',values='returned')
    for mm,c in group.groupby('mm'):
        k=src[str(mm)]
        G=np.array(k['G'])
        A=np.array(k['A'])
        assert np.linalg.matrix_rank(A)==5
        assert np.allclose(A.T@np.linalg.solve(A@A.T+0.001*np.eye(5),np.eye(5))[:,:2],G)
        xy=np.array(k['anchors'])[-1]
        assert np.linalg.norm(xy-[-.86,0,.0645])<1e-8
        delta=z[mm]-z[160]
        hit=c.hit_ms.gt(0)
        assert not ((~hit)&c.returned.eq(1)).any()
        if mm==360:
            assert ((25*c.target.abs()>=1.72)==(c.j1>0)).all()
            assert (c.effective_ms==120).all()
        out.append(dict(cohort=tag,mm=mm,n=len(c),contacts=hit.sum(),misses=(~hit).sum(),contact_no_return=hit.sum()-c.returned.sum(),
          returns=c.returned.sum(),pct=c.returned.mean()*100,j1_ms=c.j1.mean(),j2_ms=c.j2.mean(),scaled_ms=c.scaled_ms.mean(),
          err_mm=c.prior_mm.mean(),torque2_Nm=c.tau2.mean(),gain_vs_160=(delta==1).sum(),loss_vs_160=(delta==-1).sum(),
          j1_at_1p72=G[0,1]*1.72,j2_at_1=G[1,0],j1_cases=(c.j1>0).sum(),effective_ms=c.effective_ms.mean()))
s=pd.DataFrame(out)
s.to_csv('summary.csv',index=False)
a=s[s.cohort=='paired']
b=s[s.cohort=='20261214']
assert (a.contacts==300).all() and (b.misses.sum()==4)
assert a[a.returns==296].mm.to_list()==[200,220,240,260,280]
assert a[a.scaled_ms==0].mm.to_list()==list(range(200,341,20))
from style import plt,primary,secondary,save
fig,(l,r)=plt.subplots(2,1,figsize=(6.55,3.42),sharex=True)
for ax in (l,r):
    ax.axvspan(-6,190,color='#e7edf4',zorder=-5)
    ax.axvspan(350,406,color='#f7e9de',zorder=-5)
    for x in (190,350): ax.axvline(x,color='.48',lw=.65,ls=':',zorder=0)
for x,t,col in [(90,'Joint 2 limits motion',primary),(270,'No rate scaling','black'),(378,'Joint 1',secondary)]:
    l.text(x,102.2,t,fontsize=10,ha='center',color=col)
l.plot(a.mm,a.pct,'o-',color=primary,ms=3.9,mfc='white',mew=.95,label='A: original 300')
l.plot(b.mm,b.pct,'x',color=secondary,ms=5.5,mew=1.05,label='B: new 300',zorder=4)
l.set(ylim=(85,101),yticks=[86,90,94,98],ylabel='Return rate (\\%)')
l.legend(loc='lower center',ncol=2,bbox_to_anchor=(.59,.045),frameon=True,framealpha=1,facecolor='white',edgecolor='none')
r.plot(a.mm,a.j2_ms,'o-',ms=4,mfc='white',mew=.9,color=primary,label='Joint 2')
r.plot(a.mm,a.j1_ms,'s--',ms=3.0,mfc=secondary,mew=.6,color=secondary,label='Joint 1')
r.set(xlim=(-6,406),ylim=(-10,140),yticks=[0,40,80,120],xticks=[0,40,80,120,160,200,240,280,320,360,400])
r.set_xlabel('Initial forward displacement of the elbow (mm)')
r.set_ylabel('Mean time (ms)')
r.legend(loc='upper center',ncol=2,bbox_to_anchor=(.48,.97),frameon=True,framealpha=1,facecolor='white',edgecolor='none')
fig.subplots_adjust(hspace=.14,left=.12,right=.99,top=.98,bottom=.15)
save(fig,'sweep')
