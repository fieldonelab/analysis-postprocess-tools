[English](README.en.md) | [한국어](README.md)

# analysis-postprocess-tools (`apost`)

[Repository diagram](docs/구조도.md)

[![test](https://github.com/fieldonelab/analysis-postprocess-tools/actions/workflows/test.yml/badge.svg)](https://github.com/fieldonelab/analysis-postprocess-tools/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)

Convert public simulation output into report figures and numerical summaries. This Python tool reads OpenFOAM `forceCoeffs.dat` and CalculiX `.frd` and `.dat` files in the formats used by the `simulation-cases` examples. Commercial solver formats are outside its scope. Field One Lab created this sample. Users supply the allowable stress and required safety factor. No material database is included.

| Analysis | Command or functions | Output |
|---|---|---|
| Force coefficient convergence | `apost forces`, `read_force_coeffs`, `window_stats`, `convergence` | Mean and standard deviation of the last N rows, difference from the preceding window, trend, fluctuation range, standard error accounting for autocorrelation, and percentage relative to a reference |
| Stress and safety factors | `apost stress`, `read_frd`, `von_mises`, `safety_table` | Von Mises, principal and Tresca stresses, maximum, p99 and mean by coordinate interval, safety factor (allowable stress / von Mises stress) and verdict |
| Batch report | `apost report` | Coefficient history with moving average and averaging window, window sensitivity, projected stress map and cumulative distribution, regional safety-factor bars, Markdown summary and CSV |
| General numeric CSV | `apost csv`, `read_csv`, `column_stats` | Minimum, maximum, mean and p95 for named columns, limit checks and margins, plots and `summary_csv.md` |
| Reaction totals | `read_dat_blocks`, `total_force` | Sum of `*NODE PRINT` reactions for a force balance check |

## Validation

The 33 pytest cases include 30 existing tests and three CSV report tests. CI reports coverage.

- Actual OpenFOAM Ahmed body output from `simulation-cases` gives Cd **0.3059 ± 0.0066** over the last 500 iterations, consistent with the published 0.306 ± 0.007 and +7.3% relative to the experimental 0.285.
- CalculiX 2.21 results for a rectangular cantilever with forty 20-node hexahedra agree with beam theory. At x = 50 mm the upper-surface σxx is 29.996 MPa (theory 30). Tip deflection is 0.1891 mm (theory 0.1905, −0.7%). The reaction totals 99.99998 N for a 100 N load.
- Tests cover closed-form stress measures under uniaxial, pure shear and isotropic loading, rotational invariance, safety-factor decisions, parser errors, the CLI and report files.

## Quick start

```sh
pip install -e ".[dev]" && pytest -q --cov=apost
python tools/gen_fake_sweep.py
apost csv examples/fake_sweep.csv --x thickness_mm --limit max_stress_MPa=250 --limit max_defl_mm=3 --out out_csv
```

![Synthetic sweep report](figures/csv_columns_fake_sweep.png)

The example uses synthetic data generated with stress proportional to 1/t² and deflection proportional to 1/t³. The assumed limits are 250 MPa and 3 mm. A column passes if its maximum is at or below the limit. Margin = limit / maximum − 1.

Run the solver-format workflow on test fixtures:

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]" && pytest -q
sh examples/run_examples.sh
```

```python
from apost import read_force_coeffs, convergence, read_frd, von_mises, safety_table
from apost.stress import slices
fc = read_force_coeffs("forceCoeffs.dat")
convergence(fc.time, fc["Cd"], window=50)          # {'mean': 0.3059, 'converged': True, 'sem': 0.0019, ...}
f = read_frd("result.frd"); b = f.block("STRESS")
vm = von_mises(b.values[:, :6])
safety_table(vm, slices(f.coords_for(b), "x", 5), allowable=250.0, required_sf=1.5).to_markdown()
```

![Drag coefficient history](figures/Cd_history.png)
![Projected stress distribution](figures/stress_overview.png)

## Limitations

- The convergence verdict depends on the window. For the same Ahmed body history, a ten-sample window passes at iteration 1000 and fails at 1500. Inspect window sensitivity and fluctuations alongside the verdict. Residual convergence is outside scope.
- Safety factors use the static von Mises yield criterion for ductile materials. Fatigue, buckling, contact, welds and fasteners require separate assessment.
- Extrapolation from elements can inflate nodal stresses near constraints or loads. The tool offers p99 and exclusion of constrained nodes. Check suspected singularities with mesh refinement.
- The tool reads result files and does not verify mesh convergence. Stress figures project onto two axes.
- Other OpenFOAM versions, parallel restart files and FRD elements other than 20-node hexahedra have not been tested.

## Layout and licensing

In `src/apost/`, `foam.py` reads coefficients and computes statistics, `frd.py` reads CalculiX FRD, `dat.py` reads reactions, `inp.py` reads node sets, `stress.py` computes stress and safety factors, `report.py` generates figures, and `cli.py` provides the command line. See [fixture provenance](tests/fixtures/README.md), the fixture generator `tools/gen_cantilever.py`, and [benchmark and licensing notes](docs/benchmark.md).

Code uses the [MIT License](LICENSE). See [NOTICE](NOTICE) for scope. The `tests/fixtures/forceCoeffs.dat` result from simulation-cases is licensed under CC BY 4.0 and attributed to Field One Lab.

contact@fieldonelab.com · https://fieldonelab.com

When updating the Korean README, update README.en.md in the same change.
