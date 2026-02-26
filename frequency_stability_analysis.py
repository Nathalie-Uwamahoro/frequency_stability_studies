"""
=============================================================================
Project Title: Frequency Stability Analysis of the 30-Bus System Under Generator Outages using ANDES

Author  : Nathalie Uwamahoro
PhD candidate in ECE at Syracuse University
Contact : GitHub — https://github.com/Nathalie-Uwamahoro  
Version : 1.0
License : MIT 
Description
-----------
This project performs time-domain frequency stability studies on the
30-bus test system using the ANDES power system simulation library.
Each generator is represented by a GENCLS classical machine model paired
with a TGOV1 steam turbine-governor to provide primary frequency response.

Two contingency scenarios are studied:
  • N-1: Trip of the largest generator by active power output
  • N-2: Trip of the two largest generators simultaneously

Key metrics extracted: frequency nadir, ROCOF, and quasi-steady-state
frequency deviation. All figures are saved as individual high-resolution
PNG files. A full Markdown and plain-text report is auto-generated.
=============================================================================
"""

# Imports
import andes
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
import os
import pandas as pd
import urllib.request
import sys
import shutil
from datetime import datetime

from andes.io import xlsx as andes_xlsx

# ── Global font size for all figures ────────────────────────────────────────
FONTSIZE = 20
matplotlib.rcParams.update({
    'font.size':        FONTSIZE,
    'axes.titlesize':   FONTSIZE,
    'axes.labelsize':   FONTSIZE,
    'xtick.labelsize':  FONTSIZE,
    'ytick.labelsize':  FONTSIZE,
    'legend.fontsize':  FONTSIZE - 4,
    'figure.titlesize': FONTSIZE + 2,
})

AUTHOR       = "Nathalie Uwamahoro"
GITHUB_URL   = "https://github.com/Nathalie-Uwamahoro/frequency-stability-analysis"
MAIN_OUT_DIR = "frequency_studies"
CASE_FILE    = "case30.m"
os.makedirs(MAIN_OUT_DIR, exist_ok=True)
print(f"✓ Output directory: {MAIN_OUT_DIR}")

# ============================================================
# STEP 0: DOWNLOAD 30-BUS  MATPOWER CASE 
# ============================================================
if not os.path.exists(CASE_FILE):
    url = "https://raw.githubusercontent.com/MATPOWER/matpower/master/data/case30.m"
    print(f"Downloading {CASE_FILE}...")
    try:
        urllib.request.urlretrieve(url, CASE_FILE)
        print(f"✓ Downloaded {CASE_FILE}")
    except Exception as e:
        print(f"ERROR: {e}"); sys.exit(1)

andes.config_logger(stream_level=20)

# ============================================================
# STEP 1: POWER FLOW ANALYSIS
# ============================================================
print("\n" + "="*60)
print("STEP 1: Power Flow")
print("="*60)
ss_pf = andes.run(CASE_FILE, default_config=True, no_output=True)
print(f"PF converged : {ss_pf.PFlow.converged}")
print(f"Buses        : {ss_pf.Bus.n}")
print(f"Static gens  : {ss_pf.StaticGen.n}")

static_gen_df = ss_pf.StaticGen.as_df()
print("\nStatic Generator Details:")
print(static_gen_df[['u', 'name', 'idx', 'bus', 'p0', 'q0']])

# ============================================================
# STEP 2: BUILD BASE DYNAMIC EXCEL  (GENCLS + TGOV1)
# ============================================================
print("\n" + "="*60)
print("STEP 2: Building Base Dynamic Excel (GENCLS + TGOV1)")
print("="*60)

EXCEL_BASE = "case30_base_dyn.xlsx"
andes_xlsx.write(ss_pf, EXCEL_BASE)
print(f"✓ {EXCEL_BASE} created")

# ──  Model parameters Assumptions────────────────────────
GENCLS_PARAMS = dict(M=8.0, D=2.0, ra=0.0, xd1=0.2,
                     kp=0.0, kw=0.0, S1=0.0, S2=0.0,
                     gammap=1.0, gammaq=1.0)

TGOV1_PARAMS  = dict(R=0.05, T1=0.5, T2=2.0, T3=7.0,
                     Dt=0.0, VMAX=1.2, VMIN=0.0, Pmax=1.2, Pmin=0.0)

# ── Build DataFrames ─────────────────────────────────────────────────────────
gencls_rows, tgov1_rows = [], []
for _, row in static_gen_df.iterrows():
    gencls_rows.append({
        'idx': row['idx'], 'u': int(row['u']),
        'name': f"GENCLS_{row['name']}", 'bus': row['bus'],
        'gen': row['idx'], 'coi': '',
        **GENCLS_PARAMS
    })
    tgov1_rows.append({
        'idx': row['idx'], 'u': int(row['u']),
        'name': f"TGOV1_{row['name']}", 'syn': row['idx'],
        **TGOV1_PARAMS
    })

gencls_df = pd.DataFrame(gencls_rows)
tgov1_df  = pd.DataFrame(tgov1_rows)

with pd.ExcelWriter(EXCEL_BASE, engine='openpyxl', mode='a',
                    if_sheet_exists='replace') as writer:
    gencls_df.to_excel(writer, sheet_name='GENCLS', index=False)
    tgov1_df.to_excel(writer,  sheet_name='TGOV1',  index=False)

print(f"✓ {len(gencls_df)} GENCLS + {len(tgov1_df)} TGOV1 written to {EXCEL_BASE}")


# ============================================================
# HELPER: SAVE INDIVIDUAL FIGURE
# ============================================================
def savefig(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    print(f"  ✓ Saved: {path}")


# ============================================================
# MAIN CASE RUNNER
# ============================================================
def run_frequency_case(case_name, gens_to_trip, trip_time=1.0,
                       t0=0.0, tf=20.0, h=1.0/60.0):
    print("\n" + "="*80)
    print(f"RUNNING CASE: {case_name}")
    print("="*80)

    case_dir   = os.path.join(MAIN_OUT_DIR, case_name)
    fig_dir    = os.path.join(case_dir, "figures")
    os.makedirs(fig_dir, exist_ok=True)

    case_excel = f"case30_{case_name}.xlsx"
    shutil.copyfile(EXCEL_BASE, case_excel)

    # ── Toggler events ───────────────────────────────────────
    toggler_rows = [{'idx': k, 'u': 1, 'name': f'GenTrip_{g}',
                     'model': 'GENCLS', 'dev': g, 't': trip_time}
                    for k, g in enumerate(gens_to_trip, 1)]
    toggler_df = pd.DataFrame(toggler_rows)
    with pd.ExcelWriter(case_excel, engine='openpyxl', mode='a',
                        if_sheet_exists='replace') as writer:
        toggler_df.to_excel(writer, sheet_name='Toggler', index=False)
    print(f"✓ Toggler: tripping generators {gens_to_trip} at t={trip_time} s")

    # ── Dynamic simulation ───────────────────────────────────
    ss = andes.run(case_excel, default_config=True, no_output=True)
    if ss is None:
        print("ERROR: andes.run() returned None. Skipping."); return

    ss.TDS.config.t0       = t0
    ss.TDS.config.tf       = tf
    ss.TDS.config.h        = h
    ss.TDS.config.criteria = 0

    print(f"TDS: t0={t0}s  tf={tf}s  h={h:.5f}s")
    ok = ss.TDS.run()
    ss.dae.ts.unpack(df=False)
    t = ss.dae.ts.t
    x = ss.dae.ts.x

    if t is None or len(t) == 0:
        print("ERROR: No data recorded. Skipping."); return
    if not ok:
        print(f"⚠ TDS ended early at t={t[-1]:.3f} s — using partial results.")
    else:
        print(f"✓ TDS complete  (t_final = {t[-1]:.3f} s)")

    # ── Signal extraction ────────────────────────────────────
    gen_model = ss.GENCLS
    fnom      = ss.config.freq
    omega_gen = x[:, gen_model.omega.a]
    freq_gen  = omega_gen * fnom
    freq_dev  = freq_gen - fnom
    rocof_gen = np.gradient(freq_gen, t, axis=0)

    M_values  = gen_model.M.v
    weights   = M_values / np.sum(M_values)
    freq_coi  = np.sum(freq_gen * weights, axis=1)
    rocof_coi = np.gradient(freq_coi, t)

    post_mask  = t >= trip_time
    nadir_coi  = np.min(freq_coi[post_mask])
    t_nadir    = t[post_mask][np.argmin(freq_coi[post_mask])]
    max_rocof  = np.max(np.abs(rocof_coi[post_mask]))
    ss_mask    = t >= (t[-1] - 2.0)
    freq_ss    = np.mean(freq_coi[ss_mask])
    delta_f_ss = freq_ss - fnom
    total_M    = np.sum(M_values)

    print(f"\n  Nadir   : {nadir_coi:.4f} Hz at t={t_nadir:.2f} s")
    print(f"  ROCOF   : {max_rocof:.4f} Hz/s")
    print(f"  SS Δf   : {delta_f_ss:+.4f} Hz  →  {freq_ss:.4f} Hz")
    print(f"  Total H : {total_M:.2f} s")

    GEN_NAMES = gen_model.name.v
    N = gen_model.n

    # ────────────────────────────────────────────────────────
    # FIGURE 1 — All Generator Frequencies
    # ────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 7))
    for i in range(N):
        ax.plot(t, freq_gen[:, i], lw=2, label=GEN_NAMES[i])
    ax.axhline(fnom, ls='--', color='k', lw=1.5, alpha=0.5, label='Nominal')
    ax.axvline(trip_time, ls=':', color='r', lw=2, label='Generator Trip')
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('Frequency [Hz]')
    ax.set_title(f'Generator Frequencies — {case_name}')
    ax.grid(True, alpha=0.3)
    ax.legend(ncol=2)
    savefig(fig, os.path.join(fig_dir, 'fig01_gen_frequencies.png'))

    # ────────────────────────────────────────────────────────
    # FIGURE 2 — Center of Inertia (COI)  Frequency with Annotations
    # ────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 7))
    ax.plot(t, freq_coi, lw=2.5, color='steelblue', label='COI Frequency')
    ax.axhline(fnom,    ls='--', color='k',      lw=1.5, alpha=0.5,
               label=f'Nominal ({fnom} Hz)')
    ax.axhline(freq_ss, ls='-.', color='orange', lw=2,   alpha=0.9,
               label=f'Steady-state ({freq_ss:.3f} Hz)')
    ax.axvline(trip_time, ls=':', color='r', lw=2, label='Generator Trip')
    ax.plot(t_nadir, nadir_coi, 'rv', ms=14,
            label=f'Nadir = {nadir_coi:.3f} Hz  (t={t_nadir:.2f} s)')
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('COI Frequency [Hz]')
    ax.set_title(f'Centre-of-Inertia Frequency — {case_name}')
    ax.grid(True, alpha=0.3)
    ax.legend()
    savefig(fig, os.path.join(fig_dir, 'fig02_coi_frequency.png'))

    # ────────────────────────────────────────────────────────
    # FIGURE 3 — COI ROCOF
    # ────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 7))
    ax.plot(t, rocof_coi, lw=2.5, color='darkorange', label='COI ROCOF')
    ax.axhline(0, ls='--', color='k', lw=1.5, alpha=0.5)
    ax.axvline(trip_time, ls=':', color='r', lw=2, label='Generator Trip')
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('ROCOF [Hz/s]')
    ax.set_title(f'Rate of Change of Frequency (COI) — {case_name}')
    ax.grid(True, alpha=0.3)
    ax.legend()
    savefig(fig, os.path.join(fig_dir, 'fig03_coi_rocof.png'))

    # ────────────────────────────────────────────────────────
    # FIGURE 4 — Frequency Deviation Δf per Generator
    # ────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 7))
    for i in range(N):
        ax.plot(t, freq_dev[:, i], lw=2, label=GEN_NAMES[i])
    ax.axhline(0, ls='--', color='k', lw=1.5, alpha=0.5)
    ax.axvline(trip_time, ls=':', color='r', lw=2, label='Generator Trip')
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('Δf [Hz]')
    ax.set_title(f'Frequency Deviation from Nominal — {case_name}')
    ax.grid(True, alpha=0.3)
    ax.legend(ncol=2)
    savefig(fig, os.path.join(fig_dir, 'fig04_freq_deviation.png'))

    # ────────────────────────────────────────────────────────
    # FIGURE 5 — Frequency Nadir per Generator (markers)
    # ────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 7))
    for i in range(N):
        line, = ax.plot(t, freq_gen[:, i], lw=2, label=GEN_NAMES[i])
        fi_post = freq_gen[post_mask, i]
        ni = np.argmin(fi_post)
        ax.plot(t[post_mask][ni], fi_post[ni], 'v',
                color=line.get_color(), ms=12)
    ax.axhline(fnom, ls='--', color='k', lw=1.5, alpha=0.5, label='Nominal')
    ax.axvline(trip_time, ls=':', color='r', lw=2, label='Generator Trip')
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('Frequency [Hz]')
    ax.set_title(f'Frequency Nadir per Generator (▼) — {case_name}')
    ax.grid(True, alpha=0.3)
    ax.legend(ncol=2)
    savefig(fig, os.path.join(fig_dir, 'fig05_nadir_per_gen.png'))

    # ────────────────────────────────────────────────────────
    # FIGURE 6 — Frequency Error (Log Scale)
    # ────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 7))
    tol = 0.005 * fnom
    for i in range(N):
        ax.plot(t, np.abs(freq_dev[:, i]), lw=2, label=GEN_NAMES[i])
    ax.axhline(tol, ls='--', color='r', lw=2,
               label=f'0.5% band ({tol:.3f} Hz)')
    ax.set_yscale('log')
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('|Δf| [Hz]')
    ax.set_title(f'Frequency Error — Log Scale — {case_name}')
    ax.grid(True, which='both', alpha=0.3)
    ax.legend(ncol=2)
    savefig(fig, os.path.join(fig_dir, 'fig06_freq_error_log.png'))

    # ────────────────────────────────────────────────────────
    # FIGURE 7 — Phase Portrait  f  vs  ROCOF
    # ────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 7))
    for i in range(N):
        ax.plot(freq_gen[:, i], rocof_gen[:, i], lw=1.5,
                alpha=0.85, label=GEN_NAMES[i])
    ax.axhline(0,    ls='--', color='k', lw=1.5, alpha=0.4)
    ax.axvline(fnom, ls='--', color='k', lw=1.5, alpha=0.4)
    ax.set_xlabel('Frequency [Hz]')
    ax.set_ylabel('ROCOF [Hz/s]')
    ax.set_title(f'Phase Portrait (f vs df/dt) — {case_name}')
    ax.grid(True, alpha=0.3)
    ax.legend(ncol=2)
    savefig(fig, os.path.join(fig_dir, 'fig07_phase_portrait.png'))

    # ────────────────────────────────────────────────────────
    # FIGURE 8 — Per-Generator ROCOF
    # ────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(14, 7))
    for i in range(N):
        ax.plot(t, rocof_gen[:, i], lw=2, label=GEN_NAMES[i])
    ax.axhline(0, ls='--', color='k', lw=1.5, alpha=0.5)
    ax.axvline(trip_time, ls=':', color='r', lw=2, label='Generator Trip')
    ax.set_xlabel('Time [s]')
    ax.set_ylabel('ROCOF [Hz/s]')
    ax.set_title(f'ROCOF per Generator — {case_name}')
    ax.grid(True, alpha=0.3)
    ax.legend(ncol=2)
    savefig(fig, os.path.join(fig_dir, 'fig08_rocof_per_gen.png'))

    # ────────────────────────────────────────────────────────
    # CSV EXPORTS
    # ────────────────────────────────────────────────────────
    res = {'Time_s': t, 'COI_Freq_Hz': freq_coi, 'COI_ROCOF_Hz_s': rocof_coi}
    for i in range(N):
        nm = GEN_NAMES[i]
        res[f'{nm}_Freq_Hz']    = freq_gen[:, i]
        res[f'{nm}_FreqDev_Hz'] = freq_dev[:, i]
        res[f'{nm}_ROCOF_Hz_s'] = rocof_gen[:, i]
    pd.DataFrame(res).to_csv(os.path.join(case_dir, 'timeseries.csv'), index=False)

    summary_rows = []
    for i in range(N):
        fi_post = freq_gen[post_mask, i]
        ni = np.argmin(fi_post)
        summary_rows.append({
            'Generator':          GEN_NAMES[i],
            'Bus':                gen_model.bus.v[i],
            'Inertia_M_s':        M_values[i],
            'Max_Abs_Deltaf_Hz':  float(np.max(np.abs(freq_dev[:, i]))),
            'Nadir_Hz':           float(fi_post[ni]),
            'T_nadir_s':          float(t[post_mask][ni]),
            'Max_Abs_ROCOF_Hz_s': float(np.max(np.abs(rocof_gen[:, i]))),
        })
    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(os.path.join(case_dir, 'generator_summary.csv'), index=False)
    print(f"✓ CSVs saved to {case_dir}")

    # ────────────────────────────────────────────────────────
    # RETURN METRICS FOR REPORT
    # ────────────────────────────────────────────────────────
    return {
        'case_name':    case_name,
        'gens_tripped': gens_to_trip,
        'trip_time':    trip_time,
        't_final':      float(t[-1]),
        'total_H':      float(total_M),
        'nadir_coi':    float(nadir_coi),
        't_nadir':      float(t_nadir),
        'max_rocof':    float(max_rocof),
        'freq_ss':      float(freq_ss),
        'delta_f_ss':   float(delta_f_ss),
        'converged':    ok,
        'summary_df':   summary_df,
    }


# ============================================================
# RUN CASES
# ============================================================
sorted_gens        = static_gen_df.sort_values('p0', ascending=False)
largest_idx        = int(sorted_gens.iloc[0]['idx'])
second_largest_idx = int(sorted_gens.iloc[1]['idx'])

print("\nGenerator ranking by P0:")
print(sorted_gens[['name', 'idx', 'bus', 'p0']])

results = {}
results['N1'] = run_frequency_case('case_N1_generator_trip', [largest_idx])
results['N2'] = run_frequency_case('case_N2_generator_trip',
                                   [largest_idx, second_largest_idx])


# ============================================================
# REPORT WRITER
# ============================================================
def write_report(results, fmt='both'):
    """Write Markdown and/or plain-text report."""
    ts      = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    fnom    = ss_pf.config.freq
    n_buses = ss_pf.Bus.n
    n_gens  = ss_pf.StaticGen.n

    # ── Assumed parameters table ─────────────────────────────
    assumed_params = [
        # GENCLS
        ('GENCLS', 'M',      '8.0 s',  'Machine inertia constant',
         'Typical range 4–10 s for steam units;  30-bus has no dynamic data'),
        ('GENCLS', 'D',      '2.0 pu', 'Damping coefficient',
         'Commonly assumed 1–3 pu in classical studies'),
        ('GENCLS', 'ra',     '0.0 pu', 'Armature resistance',
         'Neglected in classical model — standard assumption'),
        ('GENCLS', 'xd1',    '0.2 pu', "Transient reactance x'd",
         "Typical steam generator x'd; 30-bus provides no dynamic data"),
        ('GENCLS', 'kp/kw',  '0.0',    'Saturation coefficients',
         'Saturation neglected in GENCLS classical model'),
        ('GENCLS', 'gammap/gammaq', '1.0', 'Power participation factors',
         'Full participation assumed (default)'),
        # TGOV1
        ('TGOV1',  'R',      '0.05 pu','Droop / speed regulation',
         '5% droop is standard for synchronous generators ( Std 1110)'),
        ('TGOV1',  'T1',     '0.5 s',  'Governor valve time constant',
         'Typical hydraulic servo range 0.2–1.0 s'),
        ('TGOV1',  'T2',     '2.0 s',  'Steam chest time constant',
         'Typical single-reheat steam unit'),
        ('TGOV1',  'T3',     '7.0 s',  'Reheater time constant',
         'Typical single-reheat steam unit range 5–10 s'),
        ('TGOV1',  'Dt',     '0.0',    'Turbine damping',
         'Neglected — conservative assumption'),
        ('TGOV1',  'VMAX',   '1.2 pu', 'Max valve opening',
         '20% headroom above rated output'),
        ('TGOV1',  'VMIN',   '0.0 pu', 'Min valve opening',
         'Allow full runback'),
        ('TGOV1',  'Pmax',   '1.2 pu', 'Max mechanical power output',
         'Consistent with VMAX'),
        ('TGOV1',  'Pmin',   '0.0 pu', 'Min mechanical power output',
         'Allow full runback'),
    ]

    def fmt_assumed_md(rows):
        hdr = ('| Model | Parameter | Value | Description | Justification |\n'
               '|-------|-----------|-------|-------------|---------------|\n')
        body = ''.join(
            f'| {r[0]} | `{r[1]}` | {r[2]} | {r[3]} | {r[4]} |\n'
            for r in rows)
        return hdr + body

    def fmt_assumed_txt(rows):
        lines = []
        lines.append(f"{'Model':<8} {'Param':<14} {'Value':<10} {'Description':<35} Justification")
        lines.append('-' * 105)
        for r in rows:
            lines.append(f"{r[0]:<8} {r[1]:<14} {r[2]:<10} {r[3]:<35} {r[4]}")
        return '\n'.join(lines)

    def fmt_summary_md(res):
        df = res['summary_df']
        lines = ['| Generator | Bus | M [s] | Max|Δf| [Hz] | Nadir [Hz] | t_nadir [s] | Max|ROCOF| [Hz/s] |',
                 '|-----------|-----|-------|--------------|------------|-------------|-------------------|']
        for _, row in df.iterrows():
            lines.append(
                f"| {row['Generator']} | {row['Bus']} | {row['Inertia_M_s']:.1f} "
                f"| {row['Max_Abs_Deltaf_Hz']:.4f} | {row['Nadir_Hz']:.4f} "
                f"| {row['T_nadir_s']:.2f} | {row['Max_Abs_ROCOF_Hz_s']:.4f} |")
        return '\n'.join(lines)

    def fmt_summary_txt(res):
        df = res['summary_df']
        lines = []
        hdr = f"{'Generator':<25} {'Bus':<5} {'M[s]':<6} {'Max|Δf|':<12} {'Nadir[Hz]':<12} {'t_nadir':<10} {'MaxROCOF'}"
        lines.append(hdr)
        lines.append('-' * 90)
        for _, row in df.iterrows():
            lines.append(
                f"{row['Generator']:<25} {str(row['Bus']):<5} {row['Inertia_M_s']:<6.1f} "
                f"{row['Max_Abs_Deltaf_Hz']:<12.4f} {row['Nadir_Hz']:<12.4f} "
                f"{row['T_nadir_s']:<10.2f} {row['Max_Abs_ROCOF_Hz_s']:.4f}")
        return '\n'.join(lines)

    # ── Markdown content ─────────────────────────────────────
    md = f"""# Primary Frequency Response and Stability Assessment of the 30-Bus System Under N-1 and N-2 Generator Contingencies

**Author:** {AUTHOR}
**Date:** {ts}
**Repository:** [{GITHUB_URL}]({GITHUB_URL})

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
| Number of buses | {n_buses} |
| Number of generators | {n_gens} |
| Nominal frequency | {fnom} Hz |
| Generator model | GENCLS (classical 2nd-order machine) |
| Governor model | TGOV1 (steam turbine-governor) |
| Simulation tool | ANDES (Python) |
| Integration method | Trapezoidal, fixed step h = 1/60 s |

---

## 3. Assumed Model Parameters

The 30-bus case provides only static (power flow) data.
All dynamic parameters below were assumed based on standard engineering practice
and literature for thermal/steam generating units.

{fmt_assumed_md(assumed_params)}

## 4. Simulation Results

### 4.1 N-1 Contingency — Largest Generator Trip
"""
    r1 = results['N1']
    md += f"""
- Generator(s) tripped: `{r1['gens_tripped']}`
- Trip time: {r1['trip_time']} s | Simulation duration: {r1['t_final']:.2f} s
- **Total system inertia (H_total):** {r1['total_H']:.2f} s
- **Frequency nadir (COI):** {r1['nadir_coi']:.4f} Hz at t = {r1['t_nadir']:.2f} s
- **Maximum |ROCOF|:** {r1['max_rocof']:.4f} Hz/s
- **Quasi-steady-state frequency:** {r1['freq_ss']:.4f} Hz  (Δf = {r1['delta_f_ss']:+.4f} Hz)

#### Per-Generator Summary

{fmt_summary_md(r1)}

### 4.2 N-2 Contingency — Two Largest Generators Tripped
"""
    r2 = results['N2']
    md += f"""
- Generator(s) tripped: `{r2['gens_tripped']}`
- Trip time: {r2['trip_time']} s | Simulation duration: {r2['t_final']:.2f} s
- **Total system inertia (H_total):** {r2['total_H']:.2f} s
- **Frequency nadir (COI):** {r2['nadir_coi']:.4f} Hz at t = {r2['t_nadir']:.2f} s
- **Maximum |ROCOF|:** {r2['max_rocof']:.4f} Hz/s
- **Quasi-steady-state frequency:** {r2['freq_ss']:.4f} Hz  (Δf = {r2['delta_f_ss']:+.4f} Hz)

#### Per-Generator Summary

{fmt_summary_md(r2)}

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
*Author: {AUTHOR} — {ts}*
"""

    # ── Plain-text content ────────────────────────────────────
    txt = f"""
================================================================================
  PRIMARY FREQUENCY RESPONSE AND STABILITY ASSESSMENT
  30-BUS SYSTEM — N-1 & N-2 GENERATOR CONTINGENCIES
================================================================================
Author     : {AUTHOR}
Repository : {GITHUB_URL}
Generated  : {ts}

================================================================================
1. SYSTEM DESCRIPTION
================================================================================
Test system      :  30-bus (MATPOWER)
Buses            : {n_buses}
Generators       : {n_gens}
Nominal frequency: {fnom} Hz
Generator model  : GENCLS (classical synchronous machine)
Governor model   : TGOV1 (steam turbine-governor)
Simulation tool  : ANDES (Python)

================================================================================
2. ASSUMED MODEL PARAMETERS
================================================================================
(All parameters below are assumed —  30-bus provides static data only)

{fmt_assumed_txt(assumed_params)}

================================================================================
3. N-1 RESULTS — LARGEST GENERATOR TRIP
================================================================================
Generators tripped : {r1['gens_tripped']}
Trip time          : {r1['trip_time']} s
Total inertia H    : {r1['total_H']:.2f} s
Frequency nadir    : {r1['nadir_coi']:.4f} Hz  at t = {r1['t_nadir']:.2f} s
Max |ROCOF|        : {r1['max_rocof']:.4f} Hz/s
Steady-state freq  : {r1['freq_ss']:.4f} Hz  (Delta-f = {r1['delta_f_ss']:+.4f} Hz)

Per-Generator Summary:
{fmt_summary_txt(r1)}

================================================================================
4. N-2 RESULTS — TWO LARGEST GENERATORS TRIPPED
================================================================================
Generators tripped : {r2['gens_tripped']}
Trip time          : {r2['trip_time']} s
Total inertia H    : {r2['total_H']:.2f} s
Frequency nadir    : {r2['nadir_coi']:.4f} Hz  at t = {r2['t_nadir']:.2f} s
Max |ROCOF|        : {r2['max_rocof']:.4f} Hz/s
Steady-state freq  : {r2['freq_ss']:.4f} Hz  (Delta-f = {r2['delta_f_ss']:+.4f} Hz)

Per-Generator Summary:
{fmt_summary_txt(r2)}

================================================================================
5. FIGURES (stored per case in figures/ sub-folder)
================================================================================
fig01_gen_frequencies.png   — All generator frequencies vs time
fig02_coi_frequency.png     — COI frequency (nadir + steady-state annotated)
fig03_coi_rocof.png         — COI ROCOF
fig04_freq_deviation.png    — Frequency deviation Delta-f per generator
fig05_nadir_per_gen.png     — Nadir marker per generator
fig06_freq_error_log.png    — Absolute frequency error (log scale)
fig07_phase_portrait.png    — Phase portrait: f vs ROCOF
fig08_rocof_per_gen.png     — ROCOF per generator

================================================================================
Generated by frequency_stability_analysis.py
Author: {AUTHOR} — {ts}
================================================================================
"""

    # ── Write files ───────────────────────────────────────────
    if fmt in ('md', 'both'):
        md_path = os.path.join(MAIN_OUT_DIR, 'report.md')
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(md)
        print(f"✓ Markdown report : {md_path}")

    if fmt in ('txt', 'both'):
        txt_path = os.path.join(MAIN_OUT_DIR, 'report.txt')
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write(txt)
        print(f"✓ Plain-text report: {txt_path}")


# ============================================================
# GENERATE REPORT
# ============================================================
write_report(results, fmt='both')

print("\n" + "="*80)
print("FREQUENCY STABILITY STUDIES COMPLETE!")
print(f"All outputs stored in: {MAIN_OUT_DIR}/")
print("="*80)