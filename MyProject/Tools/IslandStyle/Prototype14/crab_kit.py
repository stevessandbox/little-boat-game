"""Small beach crab. Authored 0.32 m wide, eyes toward +X, feet on Z = 0.

Vertex colour: R leg, G phase offset, B claw.
"""
import math

import numpy as np


def nz(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


class Mesh:
    def __init__(self):
        self.V, self.T, self.C = [], [], []

    def add(self, V, T, C):
        o = sum(len(v) for v in self.V)
        self.V.append(np.asarray(V, float))
        self.T.append(np.asarray(T, int) + o)
        self.C.append(np.asarray(C, float))

    def arrays(self):
        V = np.concatenate(self.V)
        T = np.concatenate(self.T)
        C = np.concatenate(self.C)
        N = np.zeros_like(V)
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        for k in range(3):
            np.add.at(N, T[:, k], f)
        UV = np.stack([0.5 + V[:, 0] / 0.32, 0.5 + V[:, 1] / 0.32], 1)
        return V, T, nz(N), C, UV


def ellipsoid(c, r, n=10, m=8):
    c, r = np.asarray(c, float), np.asarray(r, float)
    th = np.linspace(0, math.tau, n, endpoint=False)
    ph = np.linspace(0.08, math.pi - 0.08, m)
    P = []
    for p in ph:
        for t in th:
            P.append(c + r * np.array([math.cos(t) * math.sin(p), math.sin(t) * math.sin(p), math.cos(p)]))
    P.append(c + r * np.array([0, 0, 1]))
    P.append(c + r * np.array([0, 0, -1]))
    top, bot = m * n, m * n + 1
    T = []
    for i in range(m - 1):
        for j in range(n):
            a = i * n + j
            b = i * n + (j + 1) % n
            d = (i + 1) * n + j
            e = (i + 1) * n + (j + 1) % n
            T += [[a, d, e], [a, e, b]]
    for j in range(n):
        T.append([top, j, (j + 1) % n])
        T.append([bot, (m - 1) * n + (j + 1) % n, (m - 1) * n + j])
    return np.array(P), np.array(T)


def tube(a, b, r0, r1, n=6):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    z = d / max(np.linalg.norm(d), 1e-6)
    x = np.cross(z, (0, 0, 1) if abs(z[2]) < 0.9 else (1, 0, 0))
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    P = []
    for t, r in ((0, r0), (1, r1)):
        c = a + d * t
        for i in range(n):
            ang = i / n * math.tau
            P.append(c + (x * math.cos(ang) + y * math.sin(ang)) * r)
    T = []
    for i in range(n):
        j = (i + 1) % n
        T += [[i, n + i, n + j], [i, n + j, j]]
    return np.array(P), np.array(T)


def paint(V, r, g, b):
    return np.tile([r, g, b], (len(V), 1))


def crab():
    m = Mesh()
    V, T = ellipsoid((0, 0, 0.055), (0.11, 0.085, 0.038), 12, 8)
    m.add(V, T, paint(V, 0, 0, 0))
    V, T = ellipsoid((0.02, 0, 0.072), (0.07, 0.055, 0.018), 10, 6)
    m.add(V, T, paint(V, 0, 0, 0))
    for side in (-1, 1):
        V, T = tube((0.07, 0.03 * side, 0.08), (0.09, 0.035 * side, 0.13), 0.008, 0.006)
        m.add(V, T, paint(V, 0, 0, 0))
        V, T = ellipsoid((0.095, 0.036 * side, 0.138), (0.012, 0.012, 0.012), 8, 6)
        m.add(V, T, paint(V, 0, 0, 0))
        claw = (0.10, 0.07 * side, 0.05)
        V, T = tube((0.05, 0.06 * side, 0.05), claw, 0.016, 0.012)
        m.add(V, T, paint(V, 0.15, 0.2, 1))
        V, T = ellipsoid((0.13, 0.09 * side, 0.048), (0.035, 0.018, 0.014), 8, 6)
        m.add(V, T, paint(V, 0.1, 0.2, 1))
        for i, x in enumerate((-0.06, -0.02, 0.02, 0.06)):
            root = (x, 0.07 * side, 0.04)
            knee = (x + 0.01, 0.13 * side, 0.055)
            foot = (x + 0.015, 0.155 * side, 0.0)
            phase = (i * 0.25 + (0.5 if side > 0 else 0)) % 1
            V, T = tube(root, knee, 0.012, 0.009)
            m.add(V, T, paint(V, 1, phase, 0))
            V, T = tube(knee, foot, 0.009, 0.005)
            m.add(V, T, paint(V, 1, phase, 0))
    return m.arrays()


KIT = {"Beach": crab}
