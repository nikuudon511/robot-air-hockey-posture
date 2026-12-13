"""Re-run the same 300 serves at two starts, with or without the posture bias.
The first 600 replays are checked against the existing trial log. No policy training."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np, pandas as pd, mujoco as mj
from multiprocessing import Pool
m=mj.MjModel.from_xml_path("model/iiwas/single.xml")
d=mj.MjData(m)
mj.mj_setConst(m,d)
h=m.body("iiwa_1/striker_mallet").id
g=m.geom("iiwa_1/ee").id
p=m.geom("puck").id
L=np.array([1.48,1.48,1.74,1.30,2.26,2.35,2.35,5.,5.])
cap=.99*m.actuator_ctrlrange[:,1]
qinit=pd.read_csv("data/forward_geometry.csv",float_precision='round_trip').set_index("offset_mm")
home={k:qinit.loc[k,[f'q{j}' for j in range(1,10)]].values.copy() for k in (0,40)}
J=np.zeros((6,12))
I=.001*np.eye(5)
acc=np.zeros(12)
tau=acc.copy()
def run(args,trace=None):
    record,K=args
    i,mm,y,u,lat=record['serve'],record['offset_mm'],record['y0'],record['u'],record['target']
    q=home[mm]
    mj.mj_resetData(m,d)
    d.qpos[:9]=q
    mj.mj_forward(m,d)
    d.qpos[9:11]=[.12,y]
    d.qvel[9:11]=[-u,(lat-y)*u/.78]
    mj.mj_forward(m,d)
    deadline=-2*np.log(1-.39/u)
    hit=returned=sat=0
    peak=0.
    log=[]
    for k in range(1600):
        if k%4==0:
            x,b,z=d.xpos[h]
            n=d.xmat[h].reshape(3,3)[:,2]
            dx=min(1.,22*(-.64-x)) if k*.001>=deadline-.12 else 18*(-.86-x)
            dy=25*(lat-b)
            scale=max(1,np.hypot(dx,dy)/1.72)
            task=np.array([dx/scale,dy/scale,52*(.0645-z),-45*n[1],45*n[0]])
            mj.mj_jacBody(m,d,J[:3],J[3:],h)
            A=J[:5,:9]
            bias=K*(q-d.qpos[:9])
            r=bias+A.T@np.linalg.solve(A@A.T+I,task-A@bias)
            divisor=max(1,max(abs(r)/L)/.97)
            V=r/divisor
            if not hit and K:
                log.append([i,mm,k,k-1000*deadline,abs(r[1]),1/divisor,1000*abs(lat-b)])
        acc[:9]=110*(V-d.qvel[:9])
        mj.mj_mulM(m,d,tau,acc)
        bias=d.qfrc_bias[:9]-d.qfrc_passive[:9]
        v=tau[:9]
        ctrl=v+bias
        if (abs(ctrl)>cap).any():
            f=np.clip(min((cap-np.sign(v)*bias)/(abs(v)+1e-12)),0,1)
            ctrl=bias+f*v
        d.ctrl[:]=ctrl
        mj.mj_step(m,d)
        if trace is not None:trace.append([k,*d.geom_xpos[g,:2],*d.geom_xpos[p,:2],1/divisor])
        ratio=abs(d.qvel[:9])/L
        if max(ratio)>peak:
            peak=max(ratio)
            peak_step=k+1
            peak_joint=1+int(np.argmax(ratio))
        if not hit:
            sat+=int(divisor>1)
            if k==round(deadline*1000)-30: prior=1000*abs(lat-d.geom_xpos[g,1])
            if d.ncon and any(g in c.geom and p in c.geom for c in d.contact):
                hit=k
                gap=abs(d.geom_xpos[g,1]-d.geom_xpos[p,1])*1000
        if d.qpos[9]<=-.94:break
        if hit and d.qpos[9]>=0 and d.qvel[9]>0:
            returned=1
            break
    assert hit
    if K:
        assert (hit,returned,sat)==(record['contact_ms'],record['returned'],record['sat_ms']), (i,mm,hit,returned,sat,record['contact_ms'],record['sat_ms'])
        assert abs(gap-record['gap_y_mm'])<1e-6
    return [K,i,mm,sat,prior,gap,hit,returned,peak,peak_step,peak_joint],log
if __name__=='__main__':
    data=pd.read_csv('data/contacts.csv',float_precision='round_trip').query('offset_mm<=40')
    jobs=[(r,k) for k in (1.5,0.) for r in data.to_dict("records")]
    with Pool(6) as pool:
        results=pool.map(run,jobs,chunksize=8)
    a=pd.DataFrame([x[0] for x in results],columns="gain serve mm scaled_ms prior_error_mm gap_mm hit_ms returned peak_ratio peak_step peak_joint".split())
    a.to_csv('data/ablation.csv',index=False)
    b=pd.DataFrame([row for x in results for row in x[1]],columns="serve mm t_ms from_deadline_ms abs_r2 s abs_error_mm".split())
    b.to_csv("data/history.csv.gz",index=False)
    print(a.groupby(['gain','mm']).agg({'scaled_ms':'mean','prior_error_mm':'mean','gap_mm':'mean','returned':'sum','peak_ratio':'max'}).to_string())
