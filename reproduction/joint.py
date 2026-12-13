import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
from pathlib import Path
import numpy as np, mujoco as mj
from scipy.spatial.transform import Rotation
from functools import lru_cache
import csv, argparse, multiprocessing as mp

root = Path(__file__).resolve().parent
Q = np.array([0.0, -0.1961, 0.0, -1.8436, 0.0, 0.9704, 0.0, np.pi / 6, 0.0])
L = np.array([1.48, 1.48, 1.74, 1.30, 2.26, 2.35, 2.35, 5.0, 5.0])
P = np.array([-0.86, 0, 0.0645])


@lru_cache(None)
def model(deg):
    xml = (root / "model/iiwas/single.xml").read_text()
    # Use built-in XML asset resolution. Tilt at base origin around table length.
    m = mj.MjModel.from_xml_path(str(root / "model/iiwas/single.xml"))
    b = m.body("iiwa_1/base")
    b.quat[:] = [np.cos(np.deg2rad(deg) / 2), -np.sin(np.deg2rad(deg) / 2), 0, 0]
    d = mj.MjData(m)
    mj.mj_setConst(m, d)
    return (
        m,
        d,
        m.body("iiwa_1/striker_mallet").id,
        m.geom("iiwa_1/ee").id,
        m.geom("puck").id,
    )


@lru_cache(None)
def home(kind, angle):
    m, d, h, _, _ = model(angle if kind == "mount" else 0)
    mj.mj_resetData(m, d)
    d.qpos[:9] = Q

    def solve(target=None):
        def error():
            mj.mj_forward(m, d)
            z = d.xmat[h].reshape(3, 3)[:, 2]
            e = np.r_[P - d.xpos[h], -z[1], z[0]]
            if target is not None:
                e = np.r_[e, (target - d.xanchor[[3, 5]]).flatten()]
            return e

        for _ in range(40):
            e = error()
            if np.linalg.norm(e) < 1.0e-9:
                return
            j = np.empty((len(e), 9))
            for i in range(9):
                d.qpos[i] += 1.0e-6
                j[:, i] = (e - error()) / 1.0e-6
                d.qpos[i] -= 1.0e-6
            v = np.linalg.lstsq(j, e, rcond=1e-5)[0]
            d.qpos[:9] += v / max(1, np.linalg.norm(v) / 0.25)
        raise ValueError((kind, angle, e))

    solve()
    if kind == "swivel":
        s, e, w = d.xanchor[[1, 3, 5]].copy()
        for a in np.linspace(0, angle, int(abs(angle) / 3) + 1)[1:]:
            R = Rotation.from_rotvec(-np.deg2rad(a) * (w - s) / np.linalg.norm(w - s))
            solve(np.array([s + R.apply(e - s), w]))
    assert np.all(abs(d.qpos[:9]) < m.jnt_range[:9, 1])
    return d.qpos[:9].copy(), d.xanchor[3].copy()


with np.load(root / "residual.npz") as data:
    net = [data[key] for key in data.files]
