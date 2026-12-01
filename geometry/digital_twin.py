# /// script
# requires-python = ">=3.10,<3.12"
# dependencies = ["numpy", "scipy", "matplotlib", "pymoo>=0.6", "mujoco<3.3"]
# ///
"""Digital twin of the bench tests for the two final pods (Mix A ring, Mix B disc).

Simulates what TEST_PROTOCOL.md measures, with every input that isn't measured yet drawn from a
literature range (Monte Carlo), so each result comes with a spread instead of one number:
  drop   15 m fall with air drag, edge-on impact, loose sand vs firm ground  (pod_ga FEM stress)
  crush  edge-on squeeze between boards                                     (pod_ga FEM stress)
  land   200 random 3D landings: travel and resting on edge                 (MuJoCo, ga2/waves3d)
  wind   slide / lift-off / tip-over thresholds in desert wind              (drag, lift, log wind profile)
  flow   30 pods poured through a square gravity hopper                     (MuJoCo, many-body)
Germination can't be simulated honestly, so it isn't.

Run:  uv run --python 3.11 geometry/digital_twin.py [--quick]      (writes geometry/out/digital_twin.md)
"""
import argparse
import math
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

import mujoco
import numpy as np

import ga2
import moulds
import pod_ga as pg
import waves3d as w3

OUT = Path(__file__).parent / "out"
FINALS = {"Mix A ring": "Mix_A_A_tip_to_tip", "Mix B disc": "Mix_B_disc_A_tip_to_tip"}
RHO_AIR = 1.18  # kg/m^3 at 30 °C
DROP_H = 15.0  # m, the brief's "expected drop height of 12-15 metres" (upper end)

# Unmeasured inputs. Sources and reasoning in the report header (report()).
STRENGTH_MEDIAN_KPA, STRENGTH_LOG_SD = 160.0, 0.5  # adobe splitting tensile: 30-280 kPa, mean 160
GIVE_MM = {"loose sand": (10.0, 30.0), "firm ground": (2.0, 6.0)}  # stopping distance at impact
DENSITY_RANGE = (1100.0, 1400.0)  # kg/m^3, dried pressed clay-sand (model placeholder 1200)


def fall_speed(mass_kg, area_m2, cd, h=DROP_H):
    """Speed (m/s) after falling h metres from rest with quadratic drag (exact solution)."""
    vt = math.sqrt(2 * mass_kg * pg.G / (RHO_AIR * cd * area_m2))
    return vt * math.sqrt(1 - math.exp(-2 * pg.G * h / vt**2))


def dims(pod):
    """(mass kg at 1200 kg/m^3, plan area m^2, max thickness m)."""
    m = pg.evaluate(pod, argparse.Namespace(density=1.2, cost_per_kg=3.0, v0=1.0, cap=2.0), full=False)
    plan = math.pi / 4 * (pod.D**2 - pod.hole**2) * 1e-6
    return m["mass_g"] / 1000, plan, m["max_thick_mm"] / 1000


def drop_sim(pod, n, rng):
    """Survival % per ground type for an edge-on landing (the worst case the FEM model covers)."""
    mass0, plan, thick = dims(pod)
    stress = pg.impact_stress(pod, mesh=pg.FINE)  # Pa per (kg/m^3 * m/s^2)
    rho = rng.uniform(*DENSITY_RANGE, n)
    mass = mass0 * rho / 1200
    area = 0.5 * (plan + pod.D * 1e-3 * thick)  # tumbling: average of flat-on and edge-on
    v = np.array([fall_speed(m, area, cd) for m, cd in zip(mass, rng.uniform(0.8, 1.2, n))])
    strength = STRENGTH_MEDIAN_KPA * 1e3 * np.exp(rng.normal(0, STRENGTH_LOG_SD, n))
    res = {"impact speed m/s (median)": float(np.median(v))}
    for ground, (lo, hi) in GIVE_MM.items():
        decel = v**2 / (2 * rng.uniform(lo, hi, n) * 1e-3)
        res[ground] = 100 * float(np.mean(rho * decel * stress < strength))
        # strength that 95% of drops on this ground need (a target for the real crush-disc test)
        res[f"{ground}: strength for 95% kPa"] = float(np.percentile(rho * decel * stress, 95) / 1e3)
    return res


def crush_kg(pod, strength_kpa):
    """Load (kg on a bathroom scale) that cracks the pod squeezed edge-on, for a mix strength."""
    return strength_kpa * 1e3 / pg.squeeze_stress(pod) / pg.G


def wind_thresholds(pod, n, rng):
    """Mean 10 m wind speeds (m/s) at which a gust first moves a pod lying flat on sand: per sample, the
    lowest of slide, lift-off and tip-over. Drag on the edge, lift on the face, log wind profile, and a
    near-ground gust factor on top of the mean."""
    mass0, plan, thick = dims(pod)
    mass = mass0 * rng.uniform(*DENSITY_RANGE, n) / 1200
    front = pod.D * 1e-3 * thick
    cd, cl, mu = rng.uniform(0.8, 1.2, n), rng.uniform(0.1, 0.4, n), rng.uniform(0.4, 0.7, n)
    z0 = 10 ** rng.uniform(-4, -3, n)  # roughness of flat to rippled sand, m
    q = 0.5 * RHO_AIR  # dynamic pressure per (m/s)^2
    W = mass * pg.G
    # u = local wind at the pod's mid-height. Slide: cd*q*front*u^2 = mu*(W - cl*q*plan*u^2)
    u_slide = np.sqrt(mu * W / (q * (cd * front + mu * cl * plan)))
    u_lift = np.sqrt(W / (q * cl * plan))
    # Tip over the downwind edge: drag*thick/2 + lift*D/2 = W*D/2
    r = pod.D * 1e-3 / 2
    u_tip = np.sqrt(W * r / (q * (cd * front * thick / 2 + cl * plan * r)))
    u_local = np.minimum.reduce([u_slide, u_lift, u_tip])  # gust speed at the pod that moves it
    gust = rng.uniform(1.6, 2.2, n)  # near-ground peak gust / mean (turbulence intensity 0.2-0.35)
    z = thick  # top of the pod: the fastest air it feels (conservative)
    return u_local / gust * np.log(10 / z0) / np.log(z / z0), u_local


# ---------- dispenser: square gravity hopper, many-body MuJoCo ----------

def hopper_xml(pod_r, pod_hh, pod_mass, n, outlet, angle_deg=60.0, height=0.12, wall=0.002):
    """MJCF: 4 walls at angle_deg from horizontal around a square outlet of side `outlet` (m), a gate
    under the outlet, and n pods as cylinders (MuJoCo collides with convex hulls, so a lobed ring and
    a lobed disc both collide like a short cylinder)."""
    a = math.radians(angle_deg)
    L = height / math.sin(a)
    half_w = outlet / 2 + height / math.tan(a) + 0.01
    walls = []
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        c = outlet / 2 + L / 2 * math.cos(a) + wall * math.sin(a)  # inner face through the outlet edge
        cz = L / 2 * math.sin(a) - wall * math.cos(a)
        tilt = math.degrees(math.pi / 2 - a)
        if sx:
            pos, euler, size = f"{sx * c} 0 {cz}", f"0 {sx * tilt} 0", f"{wall} {half_w} {L / 2}"
        else:
            pos, euler, size = f"0 {sy * c} {cz}", f"{-sy * tilt} 0 0", f"{half_w} {wall} {L / 2}"
        walls.append(f'<geom type="box" pos="{pos}" euler="{euler}" size="{size}"/>')
    pods = []
    per_row = 3
    for i in range(n):
        x = (i % per_row - 1) * 0.045
        y = ((i // per_row) % per_row - 1) * 0.045
        z = height + 0.03 + (i // per_row**2) * 0.04
        pods.append(f'<body name="p{i}" pos="{x} {y} {z}" euler="{(i * 37) % 90} {(i * 53) % 90} 0">'
                    f'<freejoint/><geom type="cylinder" size="{pod_r} {pod_hh}" mass="{pod_mass}"/></body>')
    return f"""<mujoco>
  <option timestep="0.0005"/>
  <default><geom friction="0.5 0.005 0.0001" condim="3" solref="0.004 1"/></default>
  <worldbody>
    {''.join(walls)}
    <geom name="gate" type="box" pos="0 0 -0.003" size="{outlet} {outlet} 0.003"/>
    {''.join(pods)}
  </worldbody>
</mujoco>"""


def flow_run(args):
    """One hopper run. Returns (pods discharged, pods loaded, seconds to empty or None if jammed,
    longest pause in s). A pause of 1 s or more is a stall (an arch that later breaks); 4 s is a jam."""
    pod_r, pod_hh, pod_mass, n, outlet, seed = args
    model = mujoco.MjModel.from_xml_string(hopper_xml(pod_r, pod_hh, pod_mass, n, outlet))
    data = mujoco.MjData(model)
    rng = np.random.default_rng(seed)
    data.qvel[:] = rng.normal(0, 0.05, model.nv)  # break the symmetric start
    gate = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "gate")
    mujoco.mj_step(model, data, nstep=3000)  # fill and settle, gate closed
    model.geom_contype[gate] = model.geom_conaffinity[gate] = 0  # open the gate
    t_open, last_change, out, pause = data.time, data.time, 0, 0.0
    while data.time - t_open < 15.0:
        mujoco.mj_step(model, data, nstep=100)
        if data.warning[mujoco.mjtWarning.mjWARN_BADQACC].number:  # MuJoCo reset an unstable step
            return None
        now = int(np.sum(data.xpos[1:, 2] < -0.03))
        if now != out:
            pause = max(pause, data.time - last_change) if out else pause
            out, last_change = now, data.time
        if out == n or data.time - last_change > 4.0:  # empty, or nothing came out for 4 s: jammed
            break
    return out, n, (last_change - t_open) if out == n else None, max(pause, 0.0 if out == n else 4.0)


def flow_sim(pod, outlets_mm, seeds, n_pods, pool):
    mass, _, thick = dims(pod)
    jobs = [(pod.D / 2000, thick / 2, mass, n_pods, o / 1000, s) for o in outlets_mm for s in range(seeds)]
    res = pool.map(flow_run, jobs)
    table = {"unstable": sum(r is None for r in res)}
    for o in outlets_mm:
        runs = [r for j, r in zip(jobs, res) if abs(j[4] * 1000 - o) < 1e-9 and r is not None]
        jams = sum(r[2] is None for r in runs)
        stalls = sum(r[2] is not None and r[3] >= 1.0 for r in runs)
        times = [r[2] for r in runs if r[2] is not None]
        table[o] = {"runs": len(runs), "jammed": jams, "stalled": stalls,
                    "discharged %": 100 * sum(r[0] for r in runs) / sum(r[1] for r in runs),
                    "s to empty (median)": float(np.median(times)) if times else math.nan}
    return table


# ---------- report ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="fewer samples, no 3D landings (for a smoke test)")
    ap.add_argument("--out", type=Path, default=OUT)
    cfg = ap.parse_args(argv)
    n_mc = 2000 if cfg.quick else 20000
    pods = {k: moulds.load_pods(OUT)[v] for k, v in FINALS.items()}
    # the ring's hole is its weak point in an edge-on landing: test the same outline without it
    strength_set = pods | {"Mix A disc (option: no hole)": replace(pods["Mix A ring"], hole=0.0)}
    rng = np.random.default_rng(2026)
    outlets = [30, 35, 40, 50] if not cfg.quick else [40]
    seeds = 6 if not cfg.quick else 1

    L = ["# Digital twin: simulated bench tests (final pods, 26 mm dried)", "",
         "**These are simulations, not measurements.** Unmeasured inputs are drawn from literature ranges "
         f"({n_mc:,} Monte Carlo samples per pod), so each result shows how it depends on them. Physical tests "
         "(`TEST_PROTOCOL.md`) replace them; the crush-disc strength is the input that matters most.", "",
         "| Input | Range used | Basis |", "|---|---|---|",
         f"| Mix tensile strength | lognormal, median {STRENGTH_MEDIAN_KPA:.0f} kPa (90% between "
         f"{STRENGTH_MEDIAN_KPA * math.exp(-1.645 * STRENGTH_LOG_SD):.0f} and "
         f"{STRENGTH_MEDIAN_KPA * math.exp(1.645 * STRENGTH_LOG_SD):.0f}) | Splitting tensile strength of unfired "
         "adobe: 30 to 280 kPa, mean 160 (test-procedure study of adobe bricks). Our core has more clay (45%) plus "
         "starch, so this is likely conservative |",
         f"| Dry density | {DENSITY_RANGE[0] / 1000:.1f} to {DENSITY_RANGE[1] / 1000:.1f} g/cm³ | Pressed clay-sand; "
         "model placeholder 1.2 |",
         "| Ground give at impact | loose sand 10 to 30 mm; firm ground 2 to 6 mm | Stopping distance; firm = gravel "
         "plains and crusted flats |",
         "| Drag coefficient | 0.8 to 1.2 | Tumbling short cylinder |",
         "| Lift coefficient (lying flat) | 0.1 to 0.4 | Bluff body on a wall |",
         "| Friction on sand | 0.4 to 0.7 | Dry quartz sand on dry clay |",
         "| Sand roughness length | 0.1 to 1 mm | Flat to rippled sand |",
         "| Near-ground gust factor | 1.6 to 2.2 × the mean | Turbulence intensity 0.2 to 0.35 near the surface |", ""]

    # sizes and drop
    L += ["## 1. Drop: 15 m, landing edge-on on a lobe tip (worst case)", "",
          "| Pod | Mass (g) | Thick (mm) | Impact speed (m/s) | Survives: loose sand | Survives: firm ground "
          "| Strength needed for 95%: sand / firm |", "|---|---|---|---|---|---|---|"]
    for name, pod in strength_set.items():
        m, _, t = dims(pod)
        d = drop_sim(pod, n_mc, rng)
        L.append(f"| {name} | {m * 1000:.2f} | {t * 1000:.1f} | {d['impact speed m/s (median)']:.1f} | "
                 f"{d['loose sand']:.0f}% | {d['firm ground']:.0f}% | {d['loose sand: strength for 95% kPa']:.0f} / "
                 f"{d['firm ground: strength for 95% kPa']:.0f} kPa |")
    L += ["", "Edge-on is the hardest landing; flat landings load the pod far less, so real survival should be "
          "higher. The model is 2D linear-elastic FEM (`pod_ga.impact_stress`) and ignores the seed skin. In an "
          "edge-on landing a thicker pod gains mass as fast as strength, so thickness barely helps; removing the "
          "ring's hole does.", ""]

    # crush
    qs = [STRENGTH_MEDIAN_KPA * math.exp(z * STRENGTH_LOG_SD) for z in (-1.645, 0, 1.645)]
    L += ["## 2. Crush: squeezed edge-on between two boards", "",
          f"| Pod | Cracks at, weak mix ({qs[0]:.0f} kPa) | median mix ({qs[1]:.0f} kPa) | strong mix ({qs[2]:.0f} kPa) |",
          "|---|---|---|---|"]
    for name, pod in strength_set.items():
        L.append(f"| {name} | " + " | ".join(f"{crush_kg(pod, s):.2f} kg" for s in qs) + " |")
    L += ["", "Pods in a hopper press on each other with a few grams each, so even the weak-mix values are a large "
          "margin for handling. The crack load matters for the drop, not storage.", ""]

    # landing
    if not cfg.quick:
        q, v, w = w3.random_landings(200, seed=7)
        L += ["## 3. Landing: 200 random 3D landings (MuJoCo, hard flat ground)", "",
              "| Pod | Median travel (cm) | 90th percentile (cm) | Comes to rest on edge |", "|---|---|---|---|"]
        for name, pod in pods.items():
            med, p90, edge = ga2.landings_3d(pod, q, v, w, fast=False)
            L.append(f"| {name} | {med:.1f} | {p90:.1f} | {edge:.1f}% |")
        L += ["", "Hard ground is the worst case for rolling; sand absorbs the bounce. Every resting orientation puts "
              "a seeded face on the soil (seed skin on both faces).", ""]

    # wind
    L += ["## 4. Wind: a pod lying flat on sand", "",
          "Wind speeds are at the standard 10 m height (what weather stations report). Abu Dhabi averages about "
          "4.6 m/s with gusts to about 13 m/s (Windfinder, station height not stated); coastal maximum gusts run "
          "8 to 14 m/s (UAE University study).", "",
          "| Pod | Mean wind that moves it: median | 5th percentile (weakest case) | Moved at 10 m/s | at 13 m/s | at 20 m/s |",
          "|---|---|---|---|---|---|"]
    for name, pod in pods.items():
        u10, _ = wind_thresholds(pod, n_mc, rng)
        L.append(f"| {name} | {np.median(u10):.0f} m/s | {np.percentile(u10, 5):.0f} m/s | "
                 + " | ".join(f"{100 * np.mean(u10 < s):.1f}%" for s in (10, 13, 20)) + " |")
    L += ["", "The pod sits in the slowest air: wind 3 to 5 mm above sand is a fraction of the 10 m wind. Not "
          "modelled: sand blowing at about 7+ m/s can scour under a pod or bury it (burial helps germination), and "
          "a pod resting on a ridge or on edge is more exposed. The fan test measures this directly.", ""]

    # flow
    L += ["## 5. Dispenser: 30 pods poured through a square gravity hopper (MuJoCo)", "",
          "Walls at 60°, friction 0.5, outlet gate opened after the pods settle. A run counts as jammed if nothing "
          "comes out for 4 s, and stalled if it paused for 1 s or more but then emptied (a drone's vibration would "
          "usually break such an arch). Nabat's dispenser isn't specified; a gravity hopper with no agitator is the worst "
          f"case for bridging. {seeds} runs per outlet size with different starting jumbles.", ""]
    with Pool() as pool:
        for name, pod in pods.items():
            t = flow_sim(pod, outlets, seeds, 30, pool)
            L += [f"**{name}**", "", "| Outlet (mm) | Runs | Jammed (stuck 4 s) | Stalled then cleared (paused ≥ 1 s) "
                  "| Pods out | Seconds to empty (median) |", "|---|---|---|---|---|---|"]
            L += [f"| {o} | {r['runs']} | {r['jammed']} | {r['stalled']} | {r['discharged %']:.0f}% | "
                  f"{r['s to empty (median)']:.1f} |"
                  for o, r in t.items() if o != "unstable"]
            if t["unstable"]:
                L.append(f"\n{t['unstable']} run(s) went numerically unstable and are left out.")
            L.append("")
    L += ["Cylinders stand in for the pods (MuJoCo collides with convex hulls, which removes the lobes and the "
          "hole), so lobes catching on each other isn't modelled.", "",
          "## 6. Not simulated", "",
          "- **Germination**: depends on seed lots, water and temperature. It needs the tray test.",
          "- **Dust and chipping in handling** (tumble test), **softening in rain** (soak test), drying time.", ""]
    cfg.out.mkdir(exist_ok=True)
    (cfg.out / "digital_twin.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    sys.exit(main())
