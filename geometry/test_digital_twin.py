"""Checks for digital_twin.py. Run: uv run --python 3.11 --with pytest --with pymoo --with "mujoco<3.3" pytest geometry -q"""
import math

import numpy as np

import digital_twin as dt
import pod_ga as pg

RING = pg.Pod(26, 6, 6.4, 0, 0, 0, 1)


def test_fall_speed_limits():
    # tiny drag: free fall sqrt(2gh); huge drag: terminal velocity
    assert abs(dt.fall_speed(1.0, 1e-8, 1.0) - math.sqrt(2 * pg.G * dt.DROP_H)) < 0.01
    m, a = 0.003, 4e-4
    vt = math.sqrt(2 * m * pg.G / (dt.RHO_AIR * a))
    assert abs(dt.fall_speed(m, a, 1.0, h=1000) - vt) < 1e-6


def test_slide_threshold_matches_hand_calc_without_lift():
    class R:  # fixes every random input: cd=1, cl=0, mu=0.5, z0 irrelevant here (we check the local speed)
        def uniform(self, lo, hi, n):
            return np.full(n, {(0.8, 1.2): 1.0, (0.1, 0.4): 0.0, (0.4, 0.7): 0.5}.get((lo, hi), (lo + hi) / 2))

    mass, _, thick = dt.dims(RING)
    _, u_local = dt.wind_thresholds(RING, 1, R())
    mass *= 1250 / 1200  # density drawn at the range midpoint
    hand = math.sqrt(mass * pg.G * 0.5 / (0.5 * dt.RHO_AIR * RING.D * 1e-3 * thick))
    assert abs(u_local[0] - hand) / hand < 1e-9


def test_drop_survives_sand_better_than_firm_ground():
    d = dt.drop_sim(RING, 2000, np.random.default_rng(0))
    assert d["loose sand"] > d["firm ground"]
    assert 8 < d["impact speed m/s (median)"] < math.sqrt(2 * pg.G * dt.DROP_H)  # drag slows it below free fall


def test_hopper_with_wide_outlet_empties():
    mass, _, thick = dt.dims(RING)
    out, n, t, _ = dt.flow_run((RING.D / 2000, thick / 2, mass, 6, 0.08, 0))
    assert out == n and t is not None
