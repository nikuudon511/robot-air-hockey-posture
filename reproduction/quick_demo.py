"""First run is data only. With --physics also run two matched simulations."""
import os,subprocess,sys
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
for script in ('analyse.py','verify.py'):
    subprocess.run([sys.executable,script],check=True)
if '--physics' in sys.argv:
    import sweep as sim
    import pandas as pd
    import numpy as np
    print('MuJoCo',sim.mj.__version__)
    for mm in [0,40]:
        row=pd.read_csv('data/paired_%d.csv'%mm,float_precision='round_trip').query("serve==34").iloc[0]
        a=sim.run((mm,sim.solve(mm),34,row.y0,row.u,row.target))
        assert np.allclose(a[:len(row)],row,atol=1e-6,equal_nan=True)
        print('Serve 34, elbow shift',mm,'mm, first contact',a[18],'ms, returned',a[19])
