#!/bin/sh
# tests/fixtures 의 자료로 전체 흐름을 보는 예. 허용응력 250 MPa 은 **예시로 가정한 값**이다(재료·설계 기준은 사용자가 정한다).
set -e
cd "$(dirname "$0")/.."
apost forces tests/fixtures/forceCoeffs.dat --ref 0.285
apost stress tests/fixtures/cantilever.frd --yield 250 --required-sf 1.5 --inp tests/fixtures/cantilever.inp --exclude-set NFIX
apost report --foam tests/fixtures/forceCoeffs.dat --ref 0.285 --frd tests/fixtures/cantilever.frd --yield 250 --required-sf 1.5 \
  --inp tests/fixtures/cantilever.inp --exclude-set NFIX --out out
# 일반 CSV(가짜 설계 스윕: tools/gen_fake_sweep.py) → 통계 표·그림. 한계값은 예시로 가정한 값.
apost csv examples/fake_sweep.csv --x thickness_mm --limit max_stress_MPa=250 --limit max_defl_mm=3 --title "fake thickness sweep (synthetic)" --out out_csv
