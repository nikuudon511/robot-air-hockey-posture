from joint import *
from policy import SpaceR
from math import hypot, log
from scipy.special import expit
from scipy.optimize import linprog
import warnings

warnings.filterwarnings("ignore", message="Unrecognized options detected.*")


def init(width, window=660, still=False):
    global stationary
    stationary = still
    global view
    view = window / 1000
    global m, d, half, J, H, V, T, cap, eye, arms, tools, puck
    half = width / 2000
    suffix = {250: "", 550: "55", 1038: "full"}[width]
    m = mj.MjModel.from_xml_path(str(root / f"model/iiwas/double{suffix}.xml"))
    for i in range(m.nsite):
        if abs(abs(m.site_pos[i, 0]) - 0.974) < 0.001:
            m.site_size[i, 1] = half - 0.001
    d = mj.MjData(m)
    mj.mj_setConst(m, d)
    tools = [m.geom("iiwa_%s/ee" % i).id for i in [1, 2]]
    puck = m.geom("puck").id
    arms = [m.body("iiwa_%s/striker_mallet" % i).id for i in [1, 2]]
    J = np.zeros((6, 21))
    V = np.zeros(21)
    H = V.copy()
    T = V.copy()
    eye = 0.001 * np.eye(5)
    cap = m.actuator_ctrlrange[:, 1] * 0.99


def fold(y):
    h = 0.48735
    return h - abs((y + h) % (4 * h) - 2 * h)


def estimate(y, u, v, D):
    pred = fold(y + D * v / u)
    if 0.1 < D < 1.6 and 1.25 < u < 3.5 and abs(v) < 1.7:
        y0 = y + (D - 0.78) * v / u
        if abs(y0) < 0.30:
            a, b, w1, w2, w3, b1, b2, b3, c, e = net
            z = (np.array([y0, u, v]) - a) / b
            pred += ((np.tanh(np.tanh(z @ w1 + b1) @ w2 + b2) @ w3 + b3) * e + c).item()
    return pred


def jac(i):
    mj.mj_jacBody(m, d, J[:3], J[3:], arms[i])
    return J[:5, 9 * i : 9 * i + 9]


def solve(A, s, correction):
    # max forward velocity in the tangent direction while correcting tilt and lateral error
    r = linprog(
        -s * A[0],
        A_eq=A[1:],
        b_eq=correction,
        bounds=box,
        method="highs",
        options={"threads": 1},
    )
    if r.success and -r.fun > 0.1:
        return -r.fun, r.x
    return None, None


box = np.column_stack((-L * 0.97, L * 0.97))


def step():
    H[:18] = 110 * (V[:18] - d.qvel[:18])
    mj.mj_mulM(m, d, T, H)
    bias = d.qfrc_bias[:18] - d.qfrc_passive[:18]
    ctrl = T[:18] + bias
    if (abs(ctrl) > cap).any():
        for a in (slice(9), slice(9, 18)):
            v = T[a]
            f = max(
                0, min(1, np.min((cap[a] - np.sign(v) * bias[a]) / (abs(v) + 1e-12)))
            )
            ctrl[a] = bias[a] + v * f
    d.ctrl[:] = ctrl
    mj.mj_step(m, d)


# candidate contact normal inclinations with quadrature over angular error
angles = np.linspace(-0.52, 0.52, 53)
aa = angles[:, None] + np.arange(-5, 6)[None, :] * 0.025
C, S = np.cos(aa), np.sin(aa)
mass = np.exp(-0.5 * (np.arange(-5, 6) / 2) ** 2)
mass /= sum(mass)


def shoot(lat, u, v, vm, opp):
    # incoming velocity (-u,v), approximate normal restitution, forward-moving mallet
    impulse = 1.48 * np.maximum(0, (u + vm) * C - v * S)
    vx = impulse * C - u
    vy = v + impulse * S
    slope = vy / np.maximum(vx, 0.1)
    goal_y = lat + 1.64 * slope
    block_y = lat + 1.32 * slope
    # Reaction window starts on the return trip, at most view metres from interception.
    avail = -2 * np.log(
        np.maximum(
            0.001,
            1 - 0.5 * min(1.32, view) / np.maximum(vx - 0.5 * max(0, 1.32 - view), 0.1),
        )
    )
    clearance = abs(block_y - opp) - 0.0798 - 1.10 * np.maximum(0, avail - 0.06)
    prob = expit(clearance / 0.085) * (abs(goal_y) < half - 0.03165) * (vx > 0.82)
    value = prob @ mass
    best = np.argmax(value)
    return (
        lat - 0.0798 * np.sin(angles[best]),
        float(value[best]),
        float(lat + 1.64 * slope[best, 5]),
    )


class Player:
    def __init__(self, i, name):
        self.i = i
        self.s = 1 - 2 * i
        self.path = name[0]
        self.q = home("swivel", -int(name[1:]))[0]
        self.sl = slice(9 * i, 9 * i + 9)
        self.h = arms[i]
        self.cool = 0
        self.returning = False
        self.react = None
        self.reset()

    def reset(self):
        self.plan = None
        self.locked = False
        self.lp = None
        self.lastlp = -100

    def update(self, k):
        s = self.s
        x, y = d.qpos[18:20]
        u, v = d.qvel[18:20]
        u *= -s
        D = s * x + 0.66
        if k < self.cool or (self.returning and D > view):
            return
        if u < 0.1 or D < -0.14 or D > 1.65 or 0.5 * D > u:
            self.reset()
            return
        if self.returning and self.react is None:
            self.react = (k, D, u, y, v)
        if self.locked:
            return
        tt = -2 * log(max(0.001, 1 - 0.5 * D / u))
        lat = estimate(y, u, v, D)
        vy = v if int((y + D * v / u + 0.48735) // 0.9747) % 2 == 0 else -v
        speed = max(0.2, u - 0.5 * D)
        if self.plan is None or tt <= 0.19 or k % 60 == 0:
            vm, _ = solve(jac(self.i), s, np.zeros(4))
            self.vm = min(2.6, vm or 1.0)
        l, score, target = shoot(
            lat, speed, vy * speed / u, self.vm, d.xpos[arms[1 - self.i], 1]
        )
        l = max(-0.421, min(0.421, l))
        # curve from outside towards impact, straight on backhand for hybrid
        side = 0
        if self.path == "A" or (self.path == "H" and lat * s < 0):
            side = 1 if lat >= 0 else -1
        if self.path == "I" and lat * s < 0:
            side = -1 if lat >= 0 else 1
        side *= min(1, (0.427 - abs(l)) / 0.06)
        dur = min(0.185, 0.12 * (1.16 if side else 1) / max(0.6, 0.9 * self.vm) + 0.018)
        self.plan = (k + 1000 * tt - 1000 * dur, l, side, score, target)
        if tt <= 0.18:
            self.locked = True

    def command(self, k):
        s = self.s
        if k % 20 == 0:
            if self.path == "S":
                self.xy = self.brain.target(k, self.i, m, d, arms)
            else:
                self.update(k)
        x, y, z = d.xpos[self.h]
        x *= s
        n = d.xmat[self.h].reshape(3, 3)[:, 2]
        att = False
        if self.path == "S":
            dx = 12 * (s * self.xy[0] - x)
            dy = 12 * (self.xy[1] - y)
        elif self.plan is None:
            dx = -16 * (x + 0.86)
            dy = -21 * y
        else:
            j, l, side, _, _ = self.plan
            if k < j:
                dx = -17 * (x + 0.86)
                dy = 25 * (l + 0.06 * side - y)
            elif x < -0.655:
                sn = max(-0.8, min(0.45, (x + 0.74) / 0.15))
                co = (1 - sn * sn) ** 0.5
                dx = self.vm * co if side else self.vm
                dy = side * self.vm * sn + 26 * (l + 0.15 * side * (1 - co) - y)
                att = x > -0.86 and abs(dy) < 0.95
            else:
                dx = 17 * (-0.655 - x)
                dy = 24 * (l - y)
        scale = max(1, hypot(dx, dy) / (2.65 if att else 1.72))
        task = np.array(
            [s * dx / scale, dy / scale, 52 * (0.0645 - z), -45 * n[1], 45 * n[0]]
        )
        A = jac(self.i)
        if att and k - self.lastlp >= 20:
            self.lastlp = k
            v, self.lp = solve(A, s, task[1:])
            if v is not None:
                self.best = v
        if att and self.lp is not None:
            b = self.lp
            task[0] = s * self.best
        else:
            b = 1.5 * (self.q - d.qpos[self.sl])
        r = b + A.T @ np.linalg.solve(A @ A.T + eye, task - A @ b)
        V[self.sl] = r / max(1, (abs(r) / L).max() / 0.97)


def play(spec, record=False):
    seed, left, right = spec
    rng = np.random.default_rng(seed)
    y, u, lat = rng.uniform([-0.19, 1.4, -0.37], [0.19, 3.15, 0.37])
    dest = rng.integers(2)
    v = (lat - y) * u / 0.78
    ps = [Player(0, left), Player(1, right)]
    bot = next(p for p in ps if p.path == "S")
    for player in ps:
        player.brain = SpaceR(seed + 100000 * player.i)
    mj.mj_resetData(m, d)
    d.qpos[:18] = np.concatenate([p.q for p in ps])
    d.qpos[18:20] = [0.12 * (1 - 2 * dest), y]
    d.qvel[18:20] = [u * (2 * dest - 1), v]
    if stationary:
        sx, sy = np.random.default_rng(seed).uniform([-0.7, -0.39105], [-0.2, 0.39105])
        d.qpos[18:20] = [(1-2*dest) * sx, sy]
        d.qvel[18:20] = 0
        lat = sy
    mj.mj_forward(m, d)
    hist = []
    ev = []
    frames = []
    last = -100
    end = "timeout"
    winner = 0
    peak = ang = ze = 0
    for k in range(6000):
        if k % 4 == 0:
            mj.mj_fwdPosition(m, d)
            if record and k % 12 == 0:
                frames.append([k, *d.qpos, *d.qvel[18:20]])
            if k % 40 == 0:
                hist.append([swivel(d.xanchor[i:i+9]) for i in (0,9)])
            for p in ps:
                p.command(k)
            peak = max(peak, (abs(d.qvel[:18].reshape(2, 9)) / L).max())
            ang = max(ang, (abs(d.qpos[:18]) / m.jnt_range[:18, 1]).max())
            ze = max(
                ze, abs(0.0645 - d.xpos[arms[0], 2]), abs(0.0645 - d.xpos[arms[1], 2])
            )
        pre = d.qvel[:18].copy()
        step()
        if k - last > 50 and d.ncon:
            for c in d.contact:
                if puck in c.geom and (other := sum(c.geom) - puck) in tools:
                    p = tools.index(other)
                    last = k + 1
                    pl = ps[p].plan
                    ev.append(
                        [
                            last,
                            p,
                            None,
                            pl[3] if pl else None,
                            pl[4] if pl else None,
                            int(bool(pl and pl[2])),
                            int(ps[p].lp is not None),
                            float((1 - 2 * p) * jac(p)[0] @ pre[ps[p].sl]),
                        ]
                    )
                    for i in range(2):
                        ps[i].returning = True
                        ps[i].cool = last + (100 if i == p else 40)
                        ps[i].reset()
                    break
        if ev and k + 1 == last + 20:
            ev[-1][2] = d.qvel[18] * (1 - 2 * ev[-1][1])
        x, y = d.qpos[18:20]
        if abs(x) > 0.98 and abs(y) < half:
            end = "goal"
            winner = 1 if x > 0 else -1
            break
        if abs(x) > 1.05 or abs(y) > 0.56:
            end = "out"
            break
        if (
            abs(d.qvel[18]) < 0.025
            and k - last > 450
            and (not stationary or abs(x) < 0.15)
        ):
            end = "stall"
            break
    first = ev[0] if ev and ev[0][1] == dest else [None] * 8
    row = [
        *spec,
        end,
        winner,
        round(d.time, 4),
        len(ev),
        "LR"[dest],
        lat,
        first[2],
        first[3],
        first[4],
        first[5],
        first[6],
        peak,
        ang,
        ze,
        first[7],
        round(2000 * half),
        view,
    ]
    row += [
        ("LR"[ev[-1][1]] if ev else None),
        *(ps[1 - dest].react or (None,) * 5),
        ev[1][0] if len(ev) > 1 else None,
    ]
    first_opp = next((e for e in ev if e[1] != dest), None)
    row += [
        left if dest == 0 else right,
        "".join("LR"[e[1]] for e in ev) or "-",
        sum(e[1] == bot.i for e in ev),
        len(bot.brain.log),
        first_opp and first_opp[2],
        max(abs(a[1]) for a in bot.brain.log),
    ]
    if record:
        return row, frames + [[k + 1, *d.qpos, *d.qvel[18:20]]], ev, (hist, ps[0].brain.log, ps[1].brain.log)
    return row



def swivel(points):
    s,e,w = points[[1,3,5]]
    a = w-s
    a /= np.linalg.norm(a)
    n = np.array([-a[1],a[0],0.])
    return np.degrees(np.arctan2((e-s)@n, (e-s)@np.cross(a,n)))
