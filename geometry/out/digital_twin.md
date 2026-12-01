# Digital twin: simulated bench tests (final pods, 26 mm dried)

**These are simulations, not measurements.** Unmeasured inputs are drawn from literature ranges (20,000 Monte Carlo samples per pod), so each result shows how it depends on them. Physical tests (`TEST_PROTOCOL.md`) replace them; the crush-disc strength is the input that matters most.

| Input | Range used | Basis |
|---|---|---|
| Mix tensile strength | lognormal, median 160 kPa (90% between 70 and 364) | Splitting tensile strength of unfired adobe: 30 to 280 kPa, mean 160 (test-procedure study of adobe bricks). Our core has more clay (45%) plus starch, so this is likely conservative |
| Dry density | 1.1 to 1.4 g/cm³ | Pressed clay-sand; model placeholder 1.2 |
| Ground give at impact | loose sand 10 to 30 mm; firm ground 2 to 6 mm | Stopping distance; firm = gravel plains and crusted flats |
| Drag coefficient | 0.8 to 1.2 | Tumbling short cylinder |
| Lift coefficient (lying flat) | 0.1 to 0.4 | Bluff body on a wall |
| Friction on sand | 0.4 to 0.7 | Dry quartz sand on dry clay |
| Sand roughness length | 0.1 to 1 mm | Flat to rippled sand |
| Near-ground gust factor | 1.6 to 2.2 × the mean | Turbulence intensity 0.2 to 0.35 near the surface |

## 1. Drop: 15 m, landing edge-on on a lobe tip (worst case)

| Pod | Mass (g) | Thick (mm) | Impact speed (m/s) | Survives: loose sand | Survives: firm ground | Strength needed for 95%: sand / firm |
|---|---|---|---|---|---|---|
| Mix A ring | 2.69 | 6.4 | 11.1 | 40% | 0% | 338 / 1698 kPa |
| Mix B disc | 4.24 | 9.4 | 12.2 | 98% | 25% | 86 / 433 kPa |
| Mix A disc (option: no hole) | 2.92 | 6.4 | 11.2 | 99% | 35% | 75 / 377 kPa |

Edge-on is the hardest landing; flat landings load the pod far less, so real survival should be higher. The model is 2D linear-elastic FEM (`pod_ga.impact_stress`) and ignores the seed skin. In an edge-on landing a thicker pod gains mass as fast as strength, so thickness barely helps; removing the ring's hole does.

## 2. Crush: squeezed edge-on between two boards

| Pod | Cracks at, weak mix (70 kPa) | median mix (160 kPa) | strong mix (364 kPa) |
|---|---|---|---|
| Mix A ring | 0.21 kg | 0.47 kg | 1.07 kg |
| Mix B disc | 2.81 kg | 6.39 kg | 14.54 kg |
| Mix A disc (option: no hole) | 1.92 kg | 4.37 kg | 9.96 kg |

Pods in a hopper press on each other with a few grams each, so even the weak-mix values are a large margin for handling. The crack load matters for the drop, not storage.

## 3. Landing: 200 random 3D landings (MuJoCo, hard flat ground)

| Pod | Median travel (cm) | 90th percentile (cm) | Comes to rest on edge |
|---|---|---|---|
| Mix A ring | 11.0 | 26.1 | 1.0% |
| Mix B disc | 13.5 | 33.9 | 2.5% |

Hard ground is the worst case for rolling; sand absorbs the bounce. Every resting orientation puts a seeded face on the soil (seed skin on both faces).

## 4. Wind: a pod lying flat on sand

Wind speeds are at the standard 10 m height (what weather stations report). Abu Dhabi averages about 4.6 m/s with gusts to about 13 m/s (Windfinder, station height not stated); coastal maximum gusts run 8 to 14 m/s (UAE University study).

| Pod | Mean wind that moves it: median | 5th percentile (weakest case) | Moved at 10 m/s | at 13 m/s | at 20 m/s |
|---|---|---|---|---|---|
| Mix A ring | 19 m/s | 14 m/s | 0.0% | 1.6% | 57.4% |
| Mix B disc | 18 m/s | 14 m/s | 0.0% | 2.2% | 65.8% |

The pod sits in the slowest air: wind 3 to 5 mm above sand is a fraction of the 10 m wind. Not modelled: sand blowing at about 7+ m/s can scour under a pod or bury it (burial helps germination), and a pod resting on a ridge or on edge is more exposed. The fan test measures this directly.

## 5. Dispenser: 30 pods poured through a square gravity hopper (MuJoCo)

Walls at 60°, friction 0.5, outlet gate opened after the pods settle. A run counts as jammed if nothing comes out for 4 s, and stalled if it paused for 1 s or more but then emptied (a drone's vibration would usually break such an arch). Nabat's dispenser isn't specified; a gravity hopper with no agitator is the worst case for bridging. 6 runs per outlet size with different starting jumbles.

**Mix A ring**

| Outlet (mm) | Runs | Jammed (stuck 4 s) | Stalled then cleared (paused ≥ 1 s) | Pods out | Seconds to empty (median) |
|---|---|---|---|---|---|
| 30 | 4 | 2 | 2 | 97% | 6.6 |
| 35 | 6 | 4 | 0 | 96% | 1.1 |
| 40 | 6 | 1 | 1 | 98% | 1.6 |
| 50 | 6 | 0 | 0 | 100% | 0.4 |

2 run(s) went numerically unstable and are left out.

**Mix B disc**

| Outlet (mm) | Runs | Jammed (stuck 4 s) | Stalled then cleared (paused ≥ 1 s) | Pods out | Seconds to empty (median) |
|---|---|---|---|---|---|
| 30 | 5 | 3 | 0 | 63% | 2.0 |
| 35 | 6 | 1 | 1 | 95% | 1.2 |
| 40 | 5 | 0 | 0 | 100% | 0.9 |
| 50 | 6 | 0 | 0 | 100% | 0.7 |

2 run(s) went numerically unstable and are left out.

Cylinders stand in for the pods (MuJoCo collides with convex hulls, which removes the lobes and the hole), so lobes catching on each other isn't modelled.

## 6. Not simulated

- **Germination**: depends on seed lots, water and temperature. It needs the tray test.
- **Dust and chipping in handling** (tumble test), **softening in rain** (soak test), drying time.

