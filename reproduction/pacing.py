"""Replay F40 with the baseline command attenuation as an extra cap."""
from experiment import *
import pandas as pd
def paced(job,trace=None,horizon=1600,adjust=None):
    a,(idx,y,u,lat)=job[:2]
    wait=job[2] if len(job)>2 else 0
    home('swivel',0)
    q=reset(a)
    d.qpos[9:11]=[.12,y]
    d.qvel[9:11]=[-u,(lat-y)*u/.78]
    mj.mj_forward(m,d)
    deadline=-2*np.log(1-.39/u)
    gap=np.nan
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
            factor=max(1,max(abs(r)/L)/.97)
            V=r/(adjust(k,factor) if np.isnan(hit) else factor)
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
            gap=1000*abs(d.geom_xpos[g,1]-d.geom_xpos[p,1])
        if d.qpos[9]<=-.94: break
        if d.qpos[9]>=0 and not np.isnan(hit) and d.qvel[9]>0:
            ret=k+1
            out_speed=np.linalg.norm(d.qvel[9:11])
            break
    assert np.isfinite(theta) and np.isfinite(pv)
    return dict(gap=gap,**({'offset_mm':a[1],'wait_ms':wait,'elbow_dx_at_deadline_mm':ex} if isinstance(a,tuple) else {'angle':a}),serve=idx,y0=y,u=u,target=lat,deadline_ms=1000*deadline,
         hit=int(np.isfinite(hit)),returned=int(np.isfinite(ret)),contact_ms=hit,
         first_y_within20mm_ms=arrival,return_ms=ret,midline_speed=out_speed,
         peak_rad_s=peak,angle_ratio=pa,speed_ratio=pv,flag=int(max(pa,pv)>1),
         max_z_error_mm=1000*height,swivel_at_deadline=theta,abs_y_error_mm=err)
def compare(record):
    a=record['serve']
    sample=(a,record['y0'],record['u'],record['target'])
    timeline={}
    def adjust(k,scale):
        if mode=='base':
            timeline[k]=scale
            return scale
        if mode=='restricted' and k<record['contact_ms']:
            return max(scale,timeline[k])
        return scale
    out=[]
    for mode in ('base','restricted','normal'):
        row=paced((('mm',0 if mode=='base' else 40),sample,0),adjust=adjust)
        out.append(dict(mode=mode,**row))
    return out
if __name__=='__main__':
    data=pd.read_csv('holdout.csv',float_precision='round_trip').query('offset_mm==0 and wait_ms==0')
    with mp.Pool(6) as pool:
        results=pool.map(compare,data.to_dict('records'),chunksize=4)
    df=pd.DataFrame(sum(results,[]))
    df.to_csv('pacing.csv',index=False)
