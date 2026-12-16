"""Verify the paired comparisons and exploratory replays from archived CSVs."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import beta, binomtest


def check():
    folder = Path(__file__).resolve().parent / "results/set_c"

    def read(name):
        return pd.read_csv(folder / (name + ".csv"))

    grid = read("screen")
    assert grid.mm.tolist() == list(range(397))
    assert np.allclose(grid.worst, grid[["load_approach", "load_swing"]].max(axis=1))
    assert grid.loc[grid.worst.idxmin(), "mm"] == 106
    base, chosen = read("C_0"), read("C_106")
    inputs = ["serve", "y0", "u", "target"]
    assert base.serve.tolist() == list(range(300))
    for mm, count in [(0, 263), (40, 279), (106, 295), (200, 297), (360, 296)]:
        row = read(f"C_{mm}")
        assert row[inputs].equals(base[inputs]) and row.returned.sum() == count
    diff = chosen.returned - base.returned
    gains, losses = int((diff > 0).sum()), int((diff < 0).sum())
    assert (gains, losses) == (32, 0)
    assert (base.hit_ms[diff > 0] > 0).all()
    assert base.serve[base.hit_ms == 0].tolist() == [79, 117]
    assert not chosen.returned[base.hit_ms == 0].any()
    assert np.allclose([base.scaled_ms.mean(), chosen.scaled_ms.mean()], [128.85, 12.95], atol=.005)
    cap = read("cap").pivot(index="serve", columns="mode", values="returned")
    assert cap.capped.equals(base.returned) and cap.base.equals(base.returned)
    assert cap.normal.equals(chosen.returned)
    p = binomtest(gains, gains + losses).pvalue
    assert abs(p - 4.656612873077393e-10) < 1e-18
    n = len(diff)
    low = beta.ppf(.0125, gains, n-gains+1) - beta.ppf(.9875, losses+1, n-losses)
    high = beta.ppf(.9875, gains+1, n-gains)  # lower bound for zero losses is zero
    assert np.allclose([low*100, high*100], [5.57, 15.33], atol=.005)

    angles = read("contact_angles")
    assert angles.serve.equals(base.serve)
    paired = (base.hit_ms > 0) & (chosen.hit_ms > 0)
    assert paired.sum() == 298
    for mm, table, mean, gap in [(0, base, 8.41, 10.95), (106, chosen, 4.64, 6.26)]:
        def col(key):
            return angles[f"{key}_{mm}"]
        assert col("hit_ms").equals(table.hit_ms) and col("returned").equals(table.returned)
        dy = abs(col("py") - col("my"))
        computed = np.degrees(np.arctan2(dy, col("px") - col("mx")))
        assert np.allclose(computed, col("angle_deg"), equal_nan=True)
        assert np.allclose(dy*1000, table.gap_mm, equal_nan=True)
        assert np.allclose([computed[paired].mean(), table.gap_mm[paired].mean()], [mean, gap], atol=.005)

    starts = read("mallet_starts")
    assert starts.returns.tolist() == [295, 280, 250, 288, 279]
    for r in starts.itertuples():
        data = read(f"run{r.rear_mm}_{r.earlier_ms}")
        assert data[inputs].equals(chosen[inputs])
        assert (data.hit_ms > 0).sum() == r.hits == 300
        assert data.returned.sum() == r.returns
        assert np.allclose([data.vx.mean(), data.normal.mean(), data.gap_mm.mean(),
                            (data.hit_ms - chosen.hit_ms).mean()],
                           [r.mean_vx_mps, r.mean_normal_mps, r.mean_abs_gap_mm,
                            r.mean_delay_ms], atol=1e-6)
    print(f"Set C verified: 263 to 295 returns, 95% CI [{100*low:.2f}, {100*high:.2f}] pp, p={p:.3g}")


if __name__ == "__main__":
    check()
