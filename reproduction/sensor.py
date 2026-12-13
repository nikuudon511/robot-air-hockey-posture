from experiment import *
class Sensor:
    def __init__(self):
        self.row={}
        self.prev=-2
        self.bursts=self.rail=0
        self.peak=np.zeros(9)
        self.sat=np.zeros(9)
        self.I=np.zeros(3)
        self.ts=[]
    def after(self,k,pre,v,task,r,deadline,lat):
        R=self.row
        if not R:
            self.peak=np.maximum(self.peak,abs(d.qfrc_actuator[:9]))
            ratio=abs(r)/L
            if max(ratio)>.97:self.sat[ratio.argmax()]+=1
            if k==round(deadline*1000)-30:
                self.prior=[d.geom_xpos[g,0],1000*abs(lat-d.geom_xpos[g,1])]
        cc=[c for c in d.contact if g in c.geom and p in c.geom]
        if cc:
            if k!=self.prev+1:self.bursts+=1
            self.prev=k
            if not R:
                c=cc[0]
                n=c.frame[:3].copy()*(1 if c.geom[0]==g else -1)
                n=n[:2]/np.linalg.norm(n[:2])
                B=jac().copy()
                Z=B[:2]@null_space(B[2:])
                G=Z@Z.T
                fx,fy=1/np.sqrt(np.diag(np.linalg.inv(G)))
                W=np.empty((3,12))
                mj.mj_jacGeom(m,d,W,None,g)
                vm=W[:2]@pre
                mj.mj_jac(m,d,W,None,c.pos,h)
                vc=W[:2]@pre
                vp=pre[9:11]
                pm=d.geom_xpos[g,:2]
                pp=d.geom_xpos[p,:2]
                R.update(mx=pm[0],my=pm[1],px=pp[0],py=pp[1],gap_y_mm=1000*abs(pp[1]-pm[1]),
                    n_deg=np.degrees(np.arctan2(n[1],n[0])),abs_n_deg=abs(np.degrees(np.arctan2(n[1],n[0]))),
                    vx_m=vm[0],vy_m=vm[1],speed_m=np.linalg.norm(vm),vx_in=vp[0],vy_in=vp[1],
                    vcx=vc[0],vcy=vc[1],closing=n@(vc-vp),w=np.sqrt(np.linalg.det(G)),forward=fx,lateral=fy,
                    cond=np.linalg.cond(Z),initial_depth_mm=-c.dist*1000,
                    prior_mx=self.prior[0],prior_y_err_mm=self.prior[1],sat_ms=self.sat.sum(),
                    peak_ctrl_fraction=max(self.peak/m.actuator_ctrlrange[:,1]),swivel=swivel(d.xanchor))
                for i in range(9):
                    for key,x in [('qdot',pre[i]),('torque',d.qfrc_actuator[i]),('max_torque',self.peak[i]),('sat_ms',self.sat[i])]:
                        R[f'{key}_{i+1}']=x
                    for j in range(5):R[f'J{j+1}_{i+1}']=B[j,i]
            if self.bursts==1:
                self.I+=d.qfrc_constraint[9:12]*.001
                R.update(sep_ms=k+1,vx_out=d.qvel[9],vy_out=d.qvel[10],speed_out=np.linalg.norm(d.qvel[9:11]),imp_x=self.I[0],imp_y=self.I[1],imp_abs=np.linalg.norm(self.I[:2]),imp_deg=abs(np.degrees(np.arctan2(self.I[1],self.I[0]))))
        if any(p in c.geom and g not in c.geom for c in d.contact):
            self.rail+=1
        if R:
            if k+1==int(R['start'] if 'start' in R else k)+10:
                R.update(vx_10=d.qvel[9],vy_10=d.qvel[10])
            R.setdefault('start',k)
            if k-R['start']<60:self.ts.append([k-R['start']+1,int(bool(cc)),d.qvel[9],d.qvel[10],d.qfrc_constraint[9],d.qfrc_constraint[10]])
        self.end_x=d.qpos[9]
