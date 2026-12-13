from joint import *
from scipy.optimize import least_squares
@lru_cache(None)
def planar(mm):
    m,d,h,g,p=model(0)
    q,e=home("swivel",0)
    q=q.copy()
    ix=[1,3,5,7]
    def residual(z):
        d.qpos[:9]=q
        d.qpos[ix]=z
        mj.mj_forward(m,d)
        return np.r_[d.xpos[h,[0,2]]-P[[0,2]],d.xmat[h,2],d.xanchor[3,0]-e[0]-mm/1000]
    sol=least_squares(residual,q[ix],gtol=1e-13)
    assert np.linalg.norm(residual(sol.x))<1e-8
    return d.qpos[:9].copy(),d.xanchor[3].copy()
if __name__=='__main__':
    for i in range(-60,181,20):
        q,e=planar(i)
        print(i,e.round(3),q[[1,3,5,7]].round(3),max(abs(q)/model(0)[0].jnt_range[:9,1]))
