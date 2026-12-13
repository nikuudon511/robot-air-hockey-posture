"""Recompute the local MANIP examples and verify the paired comparisons."""
import numpy as np, pandas as pd, mujoco as mj
from scipy.linalg import null_space
m=mj.MjModel.from_xml_path('model/iiwas/single.xml')
d=mj.MjData(m)
tool=m.body('iiwa_1/striker_mallet').id
disc=m.geom('iiwa_1/ee').id
L=np.array([1.48,1.48,1.74,1.30,2.26,2.35,2.35,5.,5.])
a=pd.read_csv('data/forward_geometry.csv').set_index('offset_mm')
rows=[]
for offset in a.index:
 q=a.loc[offset,[f'q{j}' for j in range(1,10)]].values.copy()
 def forward(q):
    d.qpos[:9]=q
    mj.mj_forward(m,d)
    return d.xpos[tool].copy()
 p=forward(q)
 E=d.xanchor[3].copy()
 assert np.linalg.norm(p-[-.86,0,.0645])<1e-8
 assert np.linalg.norm(E-d.xanchor[1]-.42*np.array([np.sin(q[1]),0,np.cos(q[1])]))<1e-8
 J=np.zeros((6,12))
 mj.mj_jacBody(m,d,J[:3],J[3:],tool)
 A=J[:5,:9]
 B=A[:2]@null_space(A[2:])
 G=B@B.T
 rho=1/np.sqrt(np.diag(np.linalg.inv(G)))
 assert np.allclose(rho,a.loc[offset,['forward','lateral']])
 assert np.linalg.matrix_rank(A)==5
 assert np.linalg.matrix_rank(A[2:])==3
 # geometric Jacobian and reference-point transformation
 jm=np.empty((3,12))
 mj.mj_jacGeom(m,d,jm,None,disc)
 assert np.allclose(jm[:,:9],J[:3,:9]+np.cross(J[3:,:9].T,d.geom_xpos[disc]-p).T,atol=1e-9)
 jg=np.cross(d.xaxis[:9],p-d.xanchor[:9]).T
 assert np.allclose(jg,A[:3],atol=1e-9)
 r=A.T@np.linalg.solve(A@A.T+.001*np.eye(5),[1.,0,0,0,0])
 s=1/max(1,np.max(abs(r)/(.97*L)))
 eps=1e-6
 fd=np.column_stack([(forward(q+e)-forward(q-e))/(2*eps) for e in np.eye(9)*eps])
 err=np.max(abs(fd-A[:3]))
 assert err<1e-7
 rows.append([offset,*np.rad2deg(q[1::2]),*rho,np.sqrt(np.linalg.det(G)),r[1],s,(A@(s*r))[0],err])
o=pd.DataFrame(rows,columns='mm q2deg q4deg q6deg q8deg rhoX rhoY w r2 s forward_command J_fd_max'.split())
o.to_csv('data/local_check.csv',index=False)
print(o.to_string(index=False))
x=pd.read_csv('data/contacts.csv')
z=x.pivot(index='serve',columns='offset_mm',values='returned')
assert z.shape==(300,4) and list(z.sum())==[261,277,289,295] and x.hit.sum()==1200
gain=z.index[z[40]>z[0]]
assert len(gain)==16
for df in [x,x[x.serve.isin(gain)]]:
 print(df.groupby('offset_mm')[['sat_ms','gap_y_mm','vx_in','imp_x','vx_out','speed_out','n_deg','abs_n_deg','contact_ms']].mean().to_string())
print('all saturation on joint 2:',(x.sat_ms==x.sat_ms_2).all())
print('angle, gap, v_x:')
for k in ['abs_n_deg','gap_y_mm','vx_out']:
 x1=x.pivot(index='serve',columns='offset_mm',values=k)
 print(k,(x1[40]<x1[0]).sum(),(x1[40]>x1[0]).sum())
p=pd.read_csv('data/pacing.csv')
