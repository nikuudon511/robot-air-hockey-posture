from experiment import *
if __name__=='__main__':
    rng=np.random.default_rng(20261213)
    sample=[(i,rng.uniform(-.18,.18),rng.uniform(2.7,3.3),rng.uniform(-.42,.42)) for i in range(300)]
    with mp.Pool(int(sys.argv[1]) if len(sys.argv)>1 else 4) as pool:
        rows=pool.map(run,[(('mm',a),s,wait) for wait in [0,80] for a in [0,40,80,160] for s in sample],chunksize=12)
    save('holdout.csv',rows)
