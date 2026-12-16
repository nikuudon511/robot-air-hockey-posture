"""Reproduce the 106 mm selection and the matched tests on set C (report pp. 9–13)."""
import argparse
from pathlib import Path

import sweep as sim
import numpy as np
import pandas as pd
from local import calc

ARCHIVE = Path("results/set_c")
OUT = Path("rerun_c")
COLUMNS = """mm serve y0 u target scaled_ms j1 j2 j3 j4 j5 j6 j7 j8 j9
effective_ms prior_mm gap_mm hit_ms returned angle_ratio speed_ratio pre_speed
joint_peak peak_ms tau2 torque_limited_ms torque_to_hit_ms overload_if_limited
applied_fraction command_fraction""".split()
STARTS = [(0, 0), (20, 0), (40, 0), (20, 20), (40, 40)]


def compare(name, frame):
    expected = pd.read_csv(ARCHIVE / name)
    frame.to_csv(OUT / name, index=False)
    pd.testing.assert_frame_equal(frame, expected, check_dtype=False,
                                  check_exact=False, atol=1e-6, rtol=1e-5)
    print("Matched", name, len(frame), flush=True)


def choose():
    rows = []
    for mm in range(397):
        rates = np.array(calc(mm)["G"]) @ np.array([[0, 1], [1.72, 1]])
        loads = (abs(rates) / (.97 * sim.L[:, None])).max(axis=0)
        rows.append([mm, rates[0, 0], rates[1, 1], *loads, loads.max()])
    grid = pd.DataFrame(rows, columns="mm r1_approach r2_swing load_approach load_swing worst".split())
    winner = int(grid.loc[grid.worst.idxmin(), "mm"])
    compare("screen.csv", grid)
    print("Selected elbow displacement (mm)", winner)
    return winner


def simulate(job):
    """Keep the original launch order for all paired comparisons."""
    mm, pose, launch, start_x, lead = job
    impact = {}
    row = sim.run((mm, pose, *launch), contact=impact, start_x=start_x, lead=lead)
    if not impact:
        return row, [np.nan] * 5, [np.nan] * 4
    mallet, puck, velocity = (impact[k] for k in ("mallet", "puck", "velocity"))
    delta = puck - mallet
    angle = np.degrees(np.arctan2(abs(delta[1]), delta[0]))
    normal = velocity @ (delta / np.linalg.norm(delta))
    extra = [normal, velocity[0], mallet[0], abs(launch[-1] - puck[1]) * 1000]
    return row, [*mallet, *puck, angle], extra


def condition(pool, launches, mm, rear=0, earlier=0):
    start_x = -.86 - rear * .001
    pose = sim.solve(mm, start_x)
    assert max(abs(pose) / sim.lim) < 1
    jobs = [(mm, pose, launch, start_x, .120 + earlier * .001) for launch in launches]
    rows, centres, speed = zip(*pool.map(simulate, jobs, chunksize=4))
    table = pd.DataFrame(rows, columns=COLUMNS)
    geom = pd.DataFrame(centres, columns="mx my px py angle_deg".split())
    impact = pd.concat([table[["hit_ms", "returned"]], geom], axis=1).add_suffix(f"_{mm}")
    extra = pd.DataFrame(speed, columns="normal vx mx sep".split())
    return table, impact, pd.concat([table, extra], axis=1)


def capped(job):
    q0, q1, launch = job
    trace = {}
    baseline = sim.run((0, q0, *launch), trace=trace)
    normal = sim.run((106, q1, *launch))
    limited = sim.run((106, q1, *launch), ceiling=trace)
    return [[mode, row[1], *row[17:22]]
            for mode, row in zip(("base", "normal", "capped"), (baseline, normal, limited))]


def replay(pool, launches):
    base, a, _ = condition(pool, launches, 0)
    chosen, b, control = condition(pool, launches, 106)
    compare("C_0.csv", base)
    compare("C_106.csv", chosen)
    compare("contact_angles.csv", pd.concat([base.serve, a, b], axis=1))
    for mm in (40, 200, 360):
        compare(f"C_{mm}.csv", condition(pool, launches, mm)[0])

    q0, q1 = sim.solve(0), sim.solve(106)
    batches = pool.map(capped, [(q0, q1, launch) for launch in launches], chunksize=4)
    cols = "mode serve gap_mm hit_ms returned angle_ratio speed_ratio".split()
    compare("cap.csv", pd.DataFrame([row for batch in batches for row in batch], columns=cols))

    summary = []
    for rear, early in STARTS:
        frame = control if not rear else condition(pool, launches, 106, rear, early)[2]
        compare(f"run{rear}_{early}.csv", frame)
        change = frame.returned - control.returned
        summary.append([rear, early, (frame.hit_ms > 0).sum(), frame.returned.sum(),
                        (change > 0).sum(), (change < 0).sum(), frame.vx.mean(),
                        frame.normal.mean(), frame.gap_mm.mean(),
                        (frame.hit_ms - control.hit_ms).mean()])
    names = """rear_mm earlier_ms hits returns gains losses mean_vx_mps
               mean_normal_mps mean_abs_gap_mm mean_delay_ms""".split()
    compare("mallet_starts.csv", pd.DataFrame(summary, columns=names))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="run all C conditions and compare CSVs")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    choice = choose()
    assert choice == 106
    rng = np.random.default_rng(20261216)
    launches = [(i, rng.uniform(-.18, .18), rng.uniform(2.7, 3.3), rng.uniform(-.42, .42))
                for i in range(300)]
    if args.full:
        with sim.Pool(args.workers) as pool:
            replay(pool, launches)
    else:
        for record in capped((sim.solve(0), sim.solve(106), launches[3])):
            mode, _, gap, time, success = record[:5]
            print(f"Serve 3 / {mode}: {time} ms, {gap:.2f} mm, returned={success}")
            assert (time, success) == ((273, 1) if mode == "normal" else (282, 0))


if __name__ == "__main__":
    main()
