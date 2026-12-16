"""Reproduce the sagittal posture sweep. Run in this directory with Python 3.12."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np,pandas as pd,mujoco as mj
from scipy.optimize import least_squares,brentq
from multiprocessing import Pool
import sys
m=mj.MjModel.from_xml_path("model/iiwas/single.xml")
d=mj.MjData(m)
mj.mj_setConst(m,d)
h=m.body("iiwa_1/striker_mallet").id
g=m.geom("iiwa_1/ee").id
p=m.geom("puck").id
L=np.array([1.48,1.48,1.74,1.30,2.26,2.35,2.35,5.,5.])
cap=.99*m.actuator_ctrlrange[:,1]
qinit=pd.read_csv("data/forward_geometry.csv",float_precision='round_trip').set_index("offset_mm")
qcols=[f'q{j}' for j in range(1,10)]
q0=qinit.loc[0,qcols].values.copy()
ex=qinit.loc[0,'ex']
lim=m.jnt_range[:9,1]
J=np.zeros((6,12))
I=.001*np.eye(5)
acc=np.zeros(12)
tau=acc.copy()
def solve(mm, start_x=-.86):
    mj.mj_resetData(m,d)
    d.qpos[:9]=q0
    def err(z):
        d.qpos[1:9:2]=z
        mj.mj_forward(m,d)
        return np.r_[d.xpos[h,[0,2]]-[start_x,.0645],d.xmat[h,2],d.xanchor[3,0]-ex-mm/1000]
    z=q0[1::2]
    for step in np.linspace(0,mm,1+max(1,int(np.ceil(mm/40))))[1:]:
        def local(v):
            out=err(v);out[-1]+=(mm-step)/1000;return out
        z=least_squares(local,z,gtol=1e-14).x
    if start_x == -.86 and mm in qinit.index:
        old=qinit.loc[mm,qcols].values
        assert np.max(abs(old[1::2]-z))<1e-7
        z=old[1::2]
    assert np.linalg.norm(err(z))<1e-8 and d.xmat[h,8]<-.99999
    assert np.linalg.norm(d.xpos[h]-[start_x,0,.0645])<1e-8
    return d.qpos[:9].copy()
def run(args, *, trace=None, ceiling=None, contact=None, start_x=-.86, lead=.12):
    """Optionally record pre-contact divisors, impose a replay cap or log impact.
    The original A/B output columns and 120 ms integration window stay fixed.
    """
    mm,q,i,y,u,lat=args
    mj.mj_resetData(m,d)
    d.qpos[:9]=q
    mj.mj_forward(m,d)
    d.qpos[9:11]=[.12,y]
    d.qvel[9:11]=[-u,(lat-y)*u/.78]
    mj.mj_forward(m,d)
    deadline=-2*np.log(1-.39/u)
    hit=returned=sat=0
    peak=angle=peakB=0.
    sat_j=np.zeros(9,dtype=int)
    prior=gap=torque=np.nan
    total=0.
    scaled_steps=before=0
    peak_requested=peak_applied=peak_cmd=0.
    tmax=m.actuator_ctrlrange[:,1].copy()
    for k in range(1600):
        if k%4==0:
            x,b,z=d.xpos[h]
            n=d.xmat[h].reshape(3,3)[:,2]
            dx=min(1.,22*(-.64-x)) if k*.001>=deadline-lead else 18*(start_x-x)
            dy=25*(lat-b)
            scale=max(1,np.hypot(dx,dy)/1.72)
            task=np.array([dx/scale,dy/scale,52*(.0645-z),-45*n[1],45*n[0]])
            mj.mj_jacBody(m,d,J[:3],J[3:],h)
            A=J[:5,:9]
            bias=1.5*(q-d.qpos[:9])
            r=bias+A.T@np.linalg.solve(A@A.T+I,task-A@bias)
            R=abs(r)/L
            divisor=max(1,max(R)/.97)
            if trace is not None and not hit:
                trace[k]=divisor
            if ceiling is not None and not hit and k in ceiling:
                divisor=max(divisor,ceiling[k])
            V=r/divisor
            peak_cmd=max(peak_cmd,max(R)/divisor)
            if deadline-.12<=k*.001<deadline: total+=4/divisor
            if divisor>1: j=R.argmax()
        acc[:9]=110*(V-d.qvel[:9])
        mj.mj_mulM(m,d,tau,acc)
        bias=d.qfrc_bias[:9]-d.qfrc_passive[:9]
        v=tau[:9]
        ctrl=v+bias
        if (abs(ctrl)>cap).any():
            scaled_steps+=1
            if not hit:before+=1
            peak_requested=max(peak_requested,max(abs(ctrl)/tmax))
            f=np.clip(min((cap-np.sign(v)*bias)/(abs(v)+1e-12)),0,1)
            ctrl=bias+f*v
        d.ctrl[:]=ctrl
        if contact is not None and not hit:
            pre_velocity = d.qvel.copy()
        mj.mj_step(m,d)
        peak_applied=max(peak_applied,max(abs(d.qfrc_actuator[:9])/tmax))
        ratio=abs(d.qvel[:9])/L
        if max(ratio)>peak:
            peak=max(ratio); peak_joint=1+int(np.argmax(ratio));peak_ms=k+1
        angle=max(angle,max(abs(d.qpos[:9])/lim))
        if k==round(deadline*1000)-30: prior=1000*abs(lat-d.geom_xpos[g,1])
        if not hit:
            if divisor>1:
                sat+=1;sat_j[j]+=1
            if d.ncon and any(g in c.geom and p in c.geom for c in d.contact):
                hit=k
                if contact is not None:
                    # MuJoCo retains geometry at the start of this step.
                    jac = np.zeros((3, m.nv))
                    mj.mj_jacGeom(m, d, jac, None, g)
                    contact.update(mallet=d.geom_xpos[g,:2].copy(),
                                   puck=d.geom_xpos[p,:2].copy(),
                                   velocity=(jac @ pre_velocity)[:2])
                gap=abs(d.geom_xpos[g,1]-d.geom_xpos[p,1])*1000
                torque=abs(d.qfrc_actuator[1])
            else:peakB=peak
        if d.qpos[9]<=-.94:break
        if hit and d.qpos[9]>=0 and d.qvel[9]>0:
            returned=1
            break
    return [mm,i,y,u,lat,sat,*sat_j,total,prior,gap,hit,returned,angle,peak,peakB,peak_joint,peak_ms,torque,scaled_steps,before,peak_requested,peak_applied,peak_cmd]

def batch(offsets,sample,name):
    qmap={mm:solve(mm) for mm in offsets}
    assert all(max(abs(q)/lim)<1 for q in qmap.values())
    cols='mm serve y0 u target scaled_ms j1 j2 j3 j4 j5 j6 j7 j8 j9 effective_ms prior_mm gap_mm hit_ms returned angle_ratio speed_ratio pre_speed joint_peak peak_ms tau2 torque_limited_ms torque_to_hit_ms overload_if_limited applied_fraction command_fraction'.split()
    with Pool(7) as pool:
        for mm,q in qmap.items():
            df=pd.DataFrame(pool.map(run,[(mm,q,*r) for r in sample],chunksize=4),columns=cols)
            path=name+'_'+str(mm)+'.csv'
            ref=pd.read_csv('data/'+path)
            assert np.allclose(df[ref.columns],ref,equal_nan=True,atol=1e-6),path
            df.to_csv('audit/'+path,index=False)
            print(name,mm,df.returned.sum(),(df.hit_ms>0).sum(),round(df.scaled_ms.mean(),2),round(df.prior_mm.mean(),2),round(df.tau2.mean(),2),int((df.speed_ratio>1).sum()),int((df.angle_ratio>1).sum()),df.iloc[:,6:15].sum().to_list(),flush=True)
if __name__=='__main__':
    end=brentq(lambda mm:solve(mm)[5]-lim[5],380,400)
    print('q6 boundary (mm)',end,flush=True)
    name=sys.argv[1]
    if name=='paired':
        a=pd.read_csv('data/contacts.csv',float_precision='round_trip').query('offset_mm==0')
        sample=a[['serve','y0','u','target']].itertuples(index=False,name=None)
        sample=list(sample)
    else:
        rng=np.random.default_rng(int(name))
        sample=[(i,rng.uniform(-.18,.18),rng.uniform(2.7,3.3),rng.uniform(-.42,.42)) for i in range(300)]
    batch([int(t) for t in sys.argv[2:]] or list(range(0,381,20))+[390,396],sample,name)
