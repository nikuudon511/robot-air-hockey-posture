from instrumented import run
from sensor import Sensor,mp,np,sys
import pandas as pd
def generate(t):
    s=Sensor()
    a=run((('mm',t['offset_mm']),(t['serve'],t['y0'],t['u'],t['target']),0),sensor=s)
    for k in ['hit','returned','contact_ms','return_ms']:
        assert np.isclose(a[k],t[k],equal_nan=True),(t,k,a[k])
    assert s.row['start']==a['contact_ms']
    return dict(**a,**s.row,bursts=s.bursts,rail_ms=s.rail,end_x=s.end_x),s.ts
if __name__=='__main__':
    data=pd.read_csv('holdout.csv',float_precision='round_trip').query('wait_ms==0')
    with mp.Pool(int(sys.argv[1]) if len(sys.argv)>1 else 5) as pool:
        results=pool.map(generate,data.to_dict('records'),chunksize=8)
    df=pd.DataFrame([a for a,b in results])
    df.to_csv('contacts.csv',index=False)
    ts=pd.DataFrame([[a['offset_mm'],a['serve'],*r] for a,b in results for r in b],columns='offset_mm serve elapsed_ms contact vx vy Fx Fy'.split())
    ts.to_csv('pulse.csv.gz',index=False)
