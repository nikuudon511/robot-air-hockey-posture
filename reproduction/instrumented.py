"""Matched returns and initial manipulability, run from this directory."""
from joint import model,home,P,L,mj,np,mp,csv
from duel import swivel
from scipy.linalg import null_space
import sys
angles=list(range(-90,91,15))
m,d,h,g,p=model(0)
assert m.opt.timestep==.001 and m.nu==9
cap=m.actuator_ctrlrange[:,1]*.99
qr=m.jnt_range[:9,1]
J=np.zeros((6,12))
I=.001*np.eye(5)
acc=np.zeros(12)
tau=acc.copy()
def reset(a):
    if isinstance(a,tuple):
        from sagittal import planar
        q=planar(a[1])[0]
        a=0
    else:
        q=home('swivel',a)[0]
    assert (abs(q)<qr).all()
    mj.mj_resetData(m,d)
    d.qpos[:9]=q
    mj.mj_forward(m,d)
    assert np.linalg.norm(d.xpos[h]-P)<1e-8 and abs(swivel(d.xanchor)-a)<1e-5
    return q

def jac():
    mj.mj_jacBody(m,d,J[:3],J[3:],h)
    return J[:5,:9]

def geometry(a):
    q=reset(a)
    A=jac()
    B=A[:2]@null_space(A[2:])
    G=B@B.T
    rx,ry=1/np.sqrt(np.diag(np.linalg.inv(G)))
    return dict(**({'offset_mm':a[1]} if isinstance(a,tuple) else {'angle':a}),ex=d.xanchor[3,0],ey=d.xanchor[3,1],ez=d.xanchor[3,2],
        gxx=G[0,0],gxy=G[0,1],gyy=G[1,1],forward=rx,lateral=ry,
        w=np.sqrt(np.linalg.det(G)),condition=np.linalg.cond(B),margin_rad=min(qr-abs(q)),
        **{f'q{i+1}':v for i,v in enumerate(q)})

def serves():
    rng=np.random.default_rng(20261212)
    out=[]
    for j in range(18):
        lat=(j+.5)*.42/18
        y=rng.uniform(-.18,.18)
        for u in [1.5,2.25,3.0]:
            for s in [-1,1]:
                out.append((len(out),s*y,u,s*lat))
    return out

def run(job,trace=None,horizon=1600,sensor=None):
    a,(idx,y,u,lat)=job[:2]
    wait=job[2] if len(job)>2 else 0
    home('swivel',0)
    q=reset(a)
    d.qpos[9:11]=[.12,y]
    d.qvel[9:11]=[-u,(lat-y)*u/.78]
    mj.mj_forward(m,d)
    deadline=-2*np.log(1-.39/u)
    hit=arrival=ret=out_speed=theta=err=np.nan
    pa=pv=peak=height=0.
    V=np.zeros(9)
    for k in range(horizon):
        t=k*.001
        if trace is not None:
            trace.append([k,*d.qpos[9:11],*d.xpos[h,:2],*d.qvel[9:11]])
        if k%4==0 and k>=wait:
            x,b,z=d.xpos[h]
            n=d.xmat[h].reshape(3,3)[:,2]
            dx=min(1.,22*(-.64-x)) if t>=deadline-.12 else 18*(-.86-x)
            dy=25*(lat-b)
            scale=max(1,np.hypot(dx,dy)/1.72)
            task=np.array([dx/scale,dy/scale,52*(P[2]-z),-45*n[1],45*n[0]])
            A=jac()
            bias=1.5*(q-d.qpos[:9])
            r=bias+A.T@np.linalg.solve(A@A.T+I,task-A@bias)
            V=r/max(1,max(abs(r)/L)/.97)
        acc[:9]=110*(V-d.qvel[:9])
        mj.mj_mulM(m,d,tau,acc)
        bias=d.qfrc_bias[:9]-d.qfrc_passive[:9]
        v=tau[:9]
        ctrl=v+bias
        if (abs(ctrl)>cap).any():
            f=np.clip(min((cap-np.sign(v)*bias)/(abs(v)+1e-12)),0,1)
            ctrl=bias+f*v
        d.ctrl[:]=ctrl
        if sensor is not None: pre=d.qvel.copy()
        mj.mj_step(m,d)
        if sensor is not None: sensor.after(k,pre,V,task,r,deadline,lat)
        if trace is not None: trace[-1][3:5]=d.xpos[h,:2]
        # xpos and contacts after mj_step refer to the beginning of this step
        pa=max(pa,max(abs(d.qpos[:9])/qr))
        pv=max(pv,max(abs(d.qvel[:9])/L))
        peak=max(peak,max(abs(d.qvel[:9])))
        height=max(height,abs(d.xpos[h,2]-P[2]))
        if np.isnan(arrival) and abs(d.xpos[h,1]-lat)<=.020: arrival=k
        if k==round(1000*deadline):
            err=1000*abs(d.xpos[h,1]-lat)
            theta=swivel(d.xanchor)
            ex=1000*(d.xanchor[3,0]-home('swivel',0)[1][0])
        if np.isnan(hit) and d.ncon and any(g in c.geom and p in c.geom for c in d.contact):
            hit=k
        if d.qpos[9]<=-.94: break
        if d.qpos[9]>=0 and not np.isnan(hit) and d.qvel[9]>0:
            ret=k+1
            out_speed=np.linalg.norm(d.qvel[9:11])
            break
    assert np.isfinite(theta) and np.isfinite(pv)
    return dict(**({'offset_mm':a[1],'wait_ms':wait,'elbow_dx_at_deadline_mm':ex} if isinstance(a,tuple) else {'angle':a}),serve=idx,y0=y,u=u,target=lat,deadline_ms=1000*deadline,
         hit=int(np.isfinite(hit)),returned=int(np.isfinite(ret)),contact_ms=hit,
         first_y_within20mm_ms=arrival,return_ms=ret,midline_speed=out_speed,
         peak_rad_s=peak,angle_ratio=pa,speed_ratio=pv,flag=int(max(pa,pv)>1),
         max_z_error_mm=1000*height,swivel_at_deadline=theta,abs_y_error_mm=err)
def save(path,rows):
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
if __name__=='__main__':
    save('geometry.csv',[geometry(a) for a in angles])
    with mp.Pool(int(sys.argv[1]) if len(sys.argv)>1 else 4) as pool:
        rows=pool.map(run,[(a,s) for a in angles for s in serves()],chunksize=9)
    save('trials.csv',rows)
