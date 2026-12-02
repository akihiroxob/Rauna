# Rauna — two-moon numerical experiment archive

This directory preserves the exact C++ source and logs from the 2026-12-02 numerical experiments, plus the reproducibility script and a machine-readable summary.

- src/twomoons.cpp: original 4-body point-mass experiment.
- src/twomoons-spin.cpp: original J2, spin and planar tidal component experiment.
- results/*.txt: original stdout, 1000-year bins, TOTAL and period summaries; spin runs have a SPIN line.
- results/summary.csv: generated from the archived stdout (not new calculations).
- reproduce.sh: reproduce the original runs; writes to a new output directory, never overwrites the archived results.
- summarize.py: parse output logs into CSV.

## Reproduction

Linux/macOS or compatible POSIX shell, a C++17 compiler (original g++ 14.2.0, Linux x86_64), and Python 3 for the CSV. No external C++ library required.

```bash
bash reproduce.sh
# Optionally specify a new directory:
bash reproduce.sh ./reproduced
```

Full runs can take some time. Compiler and floating-point differences can alter individual extrema, so compare sensible numerical tolerances and qualitative stability, not byte identity.

CLI for both binaries:

```
<binary> years time_step_hours inner_phase_deg inner_inclination_deg inner_eccentricity outer_eccentricity [earth_control_for_spin]
```

The optional last argument 1 is supported by the spin binary only and enables a single-massive-moon Earth-like control; the inner particle is massless. Values and assumptions are documented in the accompanying Japanese verification note. The original programs use a simplified threshold-based FAIL condition; the script checks output, not only exit status. A TOTAL line must also be checked against the specified duration in the event of a failure.

The spin model is a numerical approximation of an axisymmetric rigid planet; the reported point-mass energy statistic is not a full spin/J2 energy conservation diagnostic. The tide metric is a projected tidal component, not an ocean or climate simulation.

For the world settings, use the Japanese documents one directory above.
