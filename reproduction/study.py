import duel as l
import numpy as np
import multiprocessing as mp, csv, sys
seeds = range(490000,490024)
def trial(spec):
    r,_,ev,(h,left,right)=l.play(spec,True)
    h=np.array(h)
    seq=r[-5]
    return [*r[:10],*r[14:17],seq,*h[0],*np.median(h[len(h)//2:],axis=0),sum(i!=j for i,j in zip(seq,seq[1:]))]
