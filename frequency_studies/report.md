# Primary Frequency Response and Stability Assessment of the 30-Bus System Under N-1 and N-2 Generator Contingencies

**Author:** Nathalie Uwamahoro
**Date:** 2026-02-26 10:56:45
**Repository:** [https://github.com/Nathalie-Uwamahoro/frequency-stability-analysis](https://github.com/Nathalie-Uwamahoro/frequency-stability-analysis)

---
---

## 1. Introduction

Frequency stability is the ability of a power system to maintain steady frequency
following a disturbance, particularly a sudden imbalance between generation and load.
When a generator trips, the kinetic energy stored in the rotating masses (inertia) of
the remaining synchronous generators momentarily arrests the frequency decline.
The turbine-governors then respond (primary frequency control) to arrest the fall and
restore balance at a new quasi-steady-state frequency.

This study quantifies the frequency response of the ** 30-bus test system** under:

- **N-1 contingency:** Trip of the largest generator (by active power output)
- **N-2 contingency:** Simultaneous trip of the two largest generators

---

## 2. System Description

| Parameter | Value |
|-----------|-------|
| Test system |  30-bus (MATPOWER format) |
| Number of buses | 30 |
| Number of generators | 6 |
| Nominal frequency | 60 Hz |
| Generator model | GENCLS (classical 2nd-order machine) |
| Governor model | TGOV1 (steam turbine-governor) |
| Simulation tool | ANDES (Python) |
| Integration method | Trapezoidal, fixed step h = 1/60 s |

---

## 3. Assumed Model Parameters

The 30-bus case provides only static (power flow) data.
All dynamic parameters below were assumed based on standard engineering practice
and literature for thermal/steam generating units.

| Model | Parameter | Value | Description | Justification |
|-------|-----------|-------|-------------|---------------|
| GENCLS | `M` | 8.0 s | Machine inertia constant | Typical range 4–10 s for steam units;  30-bus has no dynamic data |
| GENCLS | `D` | 2.0 pu | Damping coefficient | Commonly assumed 1–3 pu in classical studies |
| GENCLS | `ra` | 0.0 pu | Armature resistance | Neglected in classical model — standard assumption |
| GENCLS | `xd1` | 0.2 pu | Transient reactance x'd | Typical steam generator x'd; 30-bus provides no dynamic data |
| GENCLS | `kp/kw` | 0.0 | Saturation coefficients | Saturation neglected in GENCLS classical model |
| GENCLS | `gammap/gammaq` | 1.0 | Power participation factors | Full participation assumed (default) |
| TGOV1 | `R` | 0.05 pu | Droop / speed regulation | 5% droop is standard for synchronous generators ( Std 1110) |
| TGOV1 | `T1` | 0.5 s | Governor valve time constant | Typical hydraulic servo range 0.2–1.0 s |
| TGOV1 | `T2` | 2.0 s | Steam chest time constant | Typical single-reheat steam unit |
| TGOV1 | `T3` | 7.0 s | Reheater time constant | Typical single-reheat steam unit range 5–10 s |
| TGOV1 | `Dt` | 0.0 | Turbine damping | Neglected — conservative assumption |
| TGOV1 | `VMAX` | 1.2 pu | Max valve opening | 20% headroom above rated output |
| TGOV1 | `VMIN` | 0.0 pu | Min valve opening | Allow full runback |
| TGOV1 | `Pmax` | 1.2 pu | Max mechanical power output | Consistent with VMAX |
| TGOV1 | `Pmin` | 0.0 pu | Min mechanical power output | Allow full runback |


## 4. Simulation Results

### 4.1 N-1 Contingency — Largest Generator Trip

- Generator(s) tripped: `[2]`
- Trip time: 1.0 s | Simulation duration: 20.00 s
- **Total system inertia (H_total):** 48.00 s
- **Frequency nadir (COI):** 59.3754 Hz at t = 2.90 s
- **Maximum |ROCOF|:** 0.6724 Hz/s
- **Quasi-steady-state frequency:** 59.7534 Hz  (Δf = -0.2466 Hz)

#### Per-Generator Summary

| Generator | Bus | M [s] | Max|Δf| [Hz] | Nadir [Hz] | t_nadir [s] | Max|ROCOF| [Hz/s] |
|-----------|-----|-------|--------------|------------|-------------|-------------------|
| GENCLS_PV 2 | 2 | 8.0 | 0.0000 | 60.0000 | 1.00 | 0.0000 |
| GENCLS_PV 22 | 22 | 8.0 | 0.7707 | 59.2293 | 2.73 | 0.9041 |
| GENCLS_PV 27 | 27 | 8.0 | 0.7943 | 59.2057 | 2.97 | 1.0608 |
| GENCLS_PV 23 | 23 | 8.0 | 0.7899 | 59.2101 | 2.97 | 1.1685 |
| GENCLS_PV 13 | 13 | 8.0 | 0.7623 | 59.2377 | 2.93 | 1.1147 |
| GENCLS_Slack 1 | 1 | 8.0 | 0.8189 | 59.1811 | 2.70 | 2.0159 |

### 4.2 N-2 Contingency — Two Largest Generators Tripped

- Generator(s) tripped: `[2, 6]`
- Trip time: 1.0 s | Simulation duration: 20.00 s
- **Total system inertia (H_total):** 48.00 s
- **Frequency nadir (COI):** 58.9944 Hz at t = 2.90 s
- **Maximum |ROCOF|:** 1.0807 Hz/s
- **Quasi-steady-state frequency:** 59.6030 Hz  (Δf = -0.3970 Hz)

#### Per-Generator Summary

| Generator | Bus | M [s] | Max|Δf| [Hz] | Nadir [Hz] | t_nadir [s] | Max|ROCOF| [Hz/s] |
|-----------|-----|-------|--------------|------------|-------------|-------------------|
| GENCLS_PV 2 | 2 | 8.0 | 0.0000 | 60.0000 | 1.00 | 0.0000 |
| GENCLS_PV 22 | 22 | 8.0 | 1.5225 | 58.4775 | 2.80 | 1.6652 |
| GENCLS_PV 27 | 27 | 8.0 | 1.5358 | 58.4642 | 3.07 | 2.2399 |
| GENCLS_PV 23 | 23 | 8.0 | 1.5734 | 58.4266 | 2.97 | 1.7788 |
| GENCLS_PV 13 | 13 | 8.0 | 0.0000 | 60.0000 | 1.00 | 0.0000 |
| GENCLS_Slack 1 | 1 | 8.0 | 1.5712 | 58.4288 | 2.73 | 2.7384 |

---

## 5. Figures

Each figure is stored individually in the `figures/` sub-folder of each case directory.

| Figure | Description |
|--------|-------------|
| fig01_gen_frequencies.png | All generator frequencies vs time |
| fig02_coi_frequency.png | COI frequency with nadir and steady-state annotations |
| fig03_coi_rocof.png | Rate of Change of Frequency (COI) |
| fig04_freq_deviation.png | Frequency deviation Δf per generator |
| fig05_nadir_per_gen.png | Frequency nadir marker per generator |
| fig06_freq_error_log.png | Absolute frequency error on log scale |
| fig07_phase_portrait.png | Phase portrait: frequency vs ROCOF |
| fig08_rocof_per_gen.png | ROCOF per generator vs time |
---

*Generated automatically by `frequency_stability_analysis.py`*
*Author: Nathalie Uwamahoro — 2026-02-26 10:56:45*
