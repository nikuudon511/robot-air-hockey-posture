"""Supplementary SpaceR matched trials for sagittal home postures."""
from study import seeds,trial,mp,csv,sys,l
from sagittal import planar
old=l.home
def custom(kind,angle):
    if angle<=-1000:
        return planar(-angle-1000)
    return old(kind,angle)
def init():
    l.home=custom
    l.init(250,1650,True)
def work(spec):
    seed,a,i=spec
    pair=['S0','S0']
    if a:pair[i]='S'+str(1000+a)
    r=trial((seed,*pair))
    if a:r[i+1]='F'+str(a)
    return r
if __name__=='__main__':
    jobs=[(s,0,0) for s in seeds]+[(s,a,i) for s in seeds for a in (40,80,160) for i in [0,1]]
    with mp.Pool(int(sys.argv[1]) if len(sys.argv)>1 else 4,initializer=init) as pool,open('forward_matches.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow('seed left right end winner seconds hits start y first_vx peak_rate peak_angle height_error sequence startL startR lateL lateR exchanges'.split())
        for row in pool.imap(work,jobs):
            w.writerow(row)
            f.flush()
