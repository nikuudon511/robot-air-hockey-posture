"""NumPy inference of SpaceR 2023 Balanced. All learned parameters come from the checkpoint."""

from pathlib import Path
import numpy as np
from scipy.special import expit, softmax
from functools import lru_cache

E = "agent/wm/enc/mlp/"
R = "agent/wm/rssm/"
A = "agent/task_behavior/ac/actor/"


@lru_cache(None)
def load():
    with np.load(Path(__file__).with_name("policy.npz"), allow_pickle=False) as data:
        return {k: np.ascontiguousarray(data[k]) for k in data.files}


def layer(name, x, act=True):
    w = load()
    y = x @ w[name + "/kernel"]
    if name + "/bias" in w:
        return y + w[name + "/bias"]
    y = (y - y.mean()) / np.sqrt(y.var() + np.float32(0.001))
    y = y * w[name + "/norm/scale"] + w[name + "/norm/bias"]
    return y * expit(y) if act else y


def encode(obs):
    return layer(E + "h1", layer(E + "h0", np.sign(obs) * np.log1p(abs(obs))))


def recurrent(h, z, a, feat):
    x = layer(R + "img_in", np.concatenate((z, np.clip(a, -1, 1))))
    r, c, u = np.split(layer(R + "gru", np.concatenate((h, x)), False), 3)
    u = expit(u - 1)
    h = u * np.tanh(expit(r) * c) + (1 - u) * h
    logits = layer(
        R + "obs_stats", layer(R + "obs_out", np.concatenate((h, feat)))
    ).reshape(32, 32)
    return h, 0.99 * softmax(logits, axis=1) + 0.01 / 32


def actor(h, z):
    x = layer(A + "h1", layer(A + "h0", np.concatenate((h, z))))
    return np.tanh(layer(A + "dist_out/out", x)), 0.1 + 0.9 * expit(
        layer(A + "dist_out/std", x) + 2
    )


I = np.eye(32, dtype=np.float32)


class SpaceR:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed + 890000)
        self.h = np.tanh(load()[R + "initial"])
        self.z = I[
            layer(R + "img_stats", layer(R + "img_out", self.h))
            .reshape(32, 32)
            .argmax(1)
        ].ravel()
        self.a = np.zeros(2, np.float32)
        self.last = None
        self.t = 0
        self.hist = None
        self.log = []

    def infer(self, vec):
        self.h, p = recurrent(self.h, self.z, self.a, encode(vec))
        idx = (np.cumsum(p, axis=1) < self.rng.random((32, 1))).sum(1).clip(0, 31)
        self.z = I[idx].ravel()
        mu, std = actor(self.h, self.z)
        self.a = (mu + std * self.rng.standard_normal(2)).astype(np.float32)
        return self.a.clip(-1, 1)

    def target(self, k, i, m, d, arms):
        s = 1 - 2 * i
        q = d.qpos[9 * i : 9 * i + 7] / m.jnt_range[:7, 1]
        scale = np.array([0.94235, 0.48735])
        puck = s * d.qpos[18:20] / scale
        rot = s * np.array([np.sin(d.qpos[20]), np.cos(d.qpos[20])])
        own = s * d.xpos[arms[i], :2] / scale
        opp = s * d.xpos[arms[1 - i], :2] / scale
        now = np.array([puck, rot, own, opp]).clip(-1, 1)
        if self.hist is None:
            self.hist = np.tile(now, (10, 1, 1))
            self.last = now[2].copy()
            self.side = np.sign(puck[0])
        else:
            self.hist[:-1] = self.hist[1:]
            self.hist[-1] = now
            if self.side == np.sign(puck[0]):
                self.t += 0.02
            else:
                self.side *= -1
                self.t = 0
        obs = np.concatenate(
            (
                [self.side * self.t / 15],
                q.clip(-1, 1),
                self.hist[:, 0].ravel(),
                self.hist[-2:, 1:].transpose(1, 0, 2).ravel(),
            )
        ).astype(np.float32)
        a = self.infer(obs)
        self.last = 0.75 * self.last + 0.25 * a
        target = self.last * np.array([0.380425, 0.46585]) + np.array([-0.530425, 0])
        self.log.append((k, *a, *target, *own * scale))
        return target * s
