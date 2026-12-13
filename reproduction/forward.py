from experiment import *
from sagittal import planar
offsets=[-40,-20,0,20,40,60,80,100,120,140,160]
if __name__=='__main__':
    save('forward_geometry.csv',[geometry(('mm',a)) for a in offsets])
    with mp.Pool(int(sys.argv[1]) if len(sys.argv)>1 else 4) as pool:
        rows=pool.map(run,[(('mm',a),s,wait) for wait in [0,80] for a in offsets for s in serves()],chunksize=9)
    save('forward_trials.csv',rows)
