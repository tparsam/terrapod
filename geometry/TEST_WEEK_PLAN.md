# Test week: 24 to 30 Nov 2026

**Goal:** real numbers in the resubmission by **Mon 30 Nov** (deadline set by the Nabat admin's email of 24 Nov).
The admin asked for three things: crush, 15 m drop and tray germination results; proof the pods stay put in
wind and flow through a dispenser; and the team's supervision and lab. This plan gets all three.

Methods are in `TEST_PROTOCOL.md`. This file is the schedule and the quantities.

## Designs and quantities

Test the two final designs (`out/print/`). The narrowest-width backups are only needed if Nabat says it
measures the narrowest width.

| Make | Mould | How many | Mix | Seeds |
|---|---|---|---|---|
| Mechanical pods, Mix A | `Mix_A_A_tip_to_tip_mould_half.stl` | 20 | Skin + core, layered as in `final-design.md` §5 | None |
| Mechanical pods, Mix B | `Mix_B_disc_A_tip_to_tip_mould_half.stl` | 20 | Skin + core | None (a dried lentil for each *Calligonum* seed, to keep the core weak spot realistic) |
| Crush discs | `out/moulds/crush_test_disc_mould_half.stl` | 10 | Core mix only | None |
| Seeded pods, Mix A | Mix A mould | 10 | Skin + core | 5 cress seeds in each pod's skin (about 2 to 3 per face) |
| Seeded pods, Mix B | Mix B mould | 10 | Skin + core | 5 cress seeds in the skin |
| Shrinkage pods | Each of the two moulds | 2 | Skin + core | None |

**Cress** stands in for the native seeds because it sprouts in 2 to 4 days, so you'll have counts before
30 Nov. If you can get native seed (*Panicum*, *Cyperus*, *Eremobium*), run it alongside and report it as
"started, counts to follow".

**Print:** 6 mould halves: each of the 3 moulds twice. Use PLA or PETG, 0.2 mm layers, 3 walls, 20% infill,
cavity up, no supports.

## Materials (dry weight, about 50% spare)

| Mix | Make | Clay | Fine sand | Compost | Starch | Date-palm fibre |
|---|---|---|---|---|---|---|
| Skin | 200 g | 40 g | 120 g | 30 g | 10 g | — |
| Core | 300 g | 135 g | 141 g | — | 15 g | 4.5 g (chopped to under 5 mm) |

Leave the biochar out this week: it is ≤ 1% and only weakens the pod. Add water a little at a time until
the dough holds its shape when squeezed and no water comes out. **Write down the water added and how you
used the starch** (raw powder or cooked into a paste), because that is the recipe you'll report.

Also needed: cress seed, 3 seed trays with 3 to 4 cm of sand, a cheap anemometer (about AED 40 to 60; phone
apps aren't accurate enough), a household fan plus a hair dryer or leaf blower, a funnel or a cut plastic
bottle, calipers, a 0.01 g kitchen scale, a bathroom scale, a lidded tub, and the drop-test trays (loose sand,
plus gravel or hard-packed sand).

## Day by day

### Day 1, Tue 24 Nov: set up

- [ ] **Email a faculty member today** to ask them to supervise or advise. Ask for permission to drop from 15 m on
      campus (a 5th-floor balcony or stairwell) on Sat 28 Nov.
- [ ] Send the admin a short holding reply: thank them, say results will be in the resubmission by 30 Nov, and ask
      for the dispenser type and outlet size.
- [ ] Start printing the 6 mould halves.
- [ ] Buy the materials. Mix the skin and core doughs.
- [ ] Evening: press the **2 shrinkage pods per mould** and the **20 seeded pods** (they need about 36 h of drying
      before sowing). Number each pod in pencil and dry them in the shade.
- [ ] Record each mould's cavity diameter (27.4 mm for both).

### Day 2, Wed 25 Nov: main batch

- [ ] Measure the shrinkage pods with calipers (they shrink most in the first 24 h; measure again on Day 4).
      **Check the size rule:** a 27.4 mm mould needs under 8.8% shrinkage to stay ≥ 25 mm. If a pod is already under
      25.5 mm, stop. Re-run `mix_compare.py --shrink <measured>` and reprint before pressing the batch.
- [ ] Press the **40 mechanical pods** and **10 crush discs**. Number them `A-01`…`A-20`, `B-01`…`B-20`, `D-01`…`D-10`.
- [ ] Weigh 5 pods of each design today and every day, so you know when they are dry (weight stops changing).
- [ ] Copy `test_data_template.csv` to `test_data.csv`.

### Day 3, Thu 26 Nov: sow the germination trays

Three arms, 10 replicates each, in one tray per arm, side by side in the same light:

| Arm | What you sow |
|---|---|
| Bare seed (the reference) | 5 cress seeds on the sand surface, per spot |
| Mix A pod | 1 seeded pod laid flat, per spot |
| Mix B pod | 1 seeded pod laid flat, per spot |

- [ ] Space the spots 4 cm apart. Give every spot the same water (for example 10 mL), at the same time each day.
- [ ] Photograph the trays with a label in shot. Log each spot in a sheet: `arm, spot, day, seedlings_emerged`.
- [ ] Count every day from Day 4. A seedling counts when its shoot is visible above the pod or sand.

### Day 4, Fri 27 Nov: bench tests (pods dry after about 48 h)

Pods are dry when their weight changed less than 1% since yesterday. If not, do the non-destructive tests
today and move the crush tests to Saturday.

| Pods | Tests, in order |
|---|---|
| A-01…05, B-01…05 | Density → roll → **wind** → tumble → drying (soak on Day 5) |
| A-06…15, B-06…15 | Density → **dispenser flow** (then keep them intact for Saturday's drop) |
| A-16…20, B-16…20 | Crush (pod on a lobe tip) |
| D-01…10 | Crush (disc on its edge): gives the mix's strength |

- [ ] Run the wind test and the dispenser flow test (methods in `TEST_PROTOCOL.md`, updated 24 Nov).
- [ ] Film the crush tests (the scale's display) and one pod in the wind test.
- [ ] Germination count #1.

### Day 5, Sat 28 Nov: drop test

- [ ] 15 m drop, with a spotter and nobody below: A-06…10 and B-06…10 onto loose sand; A-11…15 and B-11…15
      onto firm ground. Grade each pod `intact`, `cracked` or `broken`, and measure how deep it sank in the sand.
- [ ] Film 2 or 3 drops in slow motion. These clips are also the Phase 2 pitch footage.
- [ ] If you can't get 15 m, use the highest you can and write the height down. Say so in the deck.
- [ ] Soak test on A-01…05 and B-01…05.
- [ ] Germination count #2.

### Day 6, Sun 29 Nov: analyse and write

- [ ] `uv run geometry/analyse_tests.py geometry/test_data.csv` → `geometry/out/test_results.md`
      (the design names are `Mix_A_A_tip_to_tip` and `Mix_B_disc_A_tip_to_tip`).
- [ ] Work out germination per arm: % of seeds emerged by day, and days to the first seedling.
- [ ] Use the result table in `TEST_PROTOCOL.md` §4 to decide whether anything needs changing (for example,
      fewer than 4 of 5 pods surviving firm ground).
- [ ] Update the deck: put the drop, tumble and crush results on the sustainability slide, the wind, flow and roll
      results on the UAV slide, and the germination chart on the germination slide. Replace "no prototype yet" with a
      photo of the real pods. Fix the slide numbering (#08 is missing).
- [ ] Germination count #3.

### Day 7, Mon 30 Nov: resubmit

- [ ] Germination count #4. Recheck the deck numbers against `test_results.md` and the germination sheet.
- [ ] Check the deck is a PDF under 10 MB, 8 to 10 slides.
- [ ] **Resubmit by midday UAE time** (the time zone isn't stated, so don't leave it to the evening).
- [ ] Send the admin the full reply with the results, the supervision and lab answer, and a note that native-seed
      counts will follow.

## What to report, even if it's bad

Report every result, including failures. If pods break on firm ground, say how many, what you changed, and when the
re-test will be. One honest round of testing and fixing beats a model-only proposal for the "track record" score.

## After 30 Nov

Keep counting the trays to 14 days (about 10 Dec) and keep the native-seed trays going. Those numbers go into the
Phase 2 live pitch.
