"""Recompute raw simulations in a separate directory and check against archived logs."""
from pathlib import Path
import sys, subprocess, shutil, os
import pandas as pd, numpy as np
root=Path(__file__).resolve().parent
os.chdir(root)
work=root/('rerun_matches' if '--matches' in sys.argv else 'rerun')
work.mkdir(exist_ok=True)
(work/'data').mkdir(exist_ok=True)
(work/'audit').mkdir(exist_ok=True)
shutil.copytree('model',work/'model',dirs_exist_ok=True)
for path in root.glob('*.py'):shutil.copy(path,work)
for path in root.glob('*.npz'):shutil.copy(path,work)
def run(*args):
    print("Running",*args,flush=True)
    subprocess.run([sys.executable,*args],cwd=work,check=True)
def compare(name,folder='',move=False):
    a=work/folder/name
    b=root/'data'/name
    u=pd.read_csv(a);v=pd.read_csv(b)
    assert list(u.columns)==list(v.columns)
    pd.testing.assert_frame_equal(u,v,check_dtype=False,check_exact=False,rtol=1e-5,atol=1e-6)
    if move:shutil.copy(a,work/'data'/name)
    print("Matched",name,len(u),flush=True)
if __name__=='__main__':
    if '--matches' in sys.argv:
        run("forward_play.py","5")
        compare('forward_matches.csv')
        sys.exit()
    run("forward.py")
    compare('forward_trials.csv',move=True)
    compare('forward_geometry.csv',move=True)
    run("holdout.py")
    compare("holdout.csv",move=True)
    run("measure.py")
    compare('contacts.csv',move=True)
    run("pacing.py")
    compare("pacing.csv",move=True)
    run("replay.py")
    compare("history.csv.gz","data")
    compare("ablation.csv","data")
    run("local.py")
    run("check.py")
    if '--interventions' not in sys.argv:
        for path in list(Path('data').glob('paired_*.csv'))+list(Path('data').glob('20261214_*.csv')):
            shutil.copy(path,work/'data')
        run('sweep.py','paired')
        run('sweep.py','20261214',*'0 40 160 180 200 240 280 320 340 360 396'.split())
        for path in (work/'audit').glob('*.csv'):
            pd.testing.assert_frame_equal(pd.read_csv(path),pd.read_csv('audit/'+path.name),check_exact=False,atol=1e-6,rtol=1e-5)
    print('Checks complete.')
