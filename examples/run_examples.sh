#!/bin/sh
# tests/fixtures 의 자료로 전체 흐름을 보는 예. 허용응력 250 MPa 은 **예시로 가정한 값**이다(재료·설계 기준은 사용자가 정한다).
set -e
cd "$(dirname "$0")/.."
apost forces tests/fixtures/forceCoeffs.dat --ref 0.285
apost stress tests/fixtures/cantilever.frd --yield 250 --required-sf 1.5 --inp tests/fixtures/cantilever.inp --exclude-set NFIX
apost report --foam tests/fixtures/forceCoeffs.dat --ref 0.285 --frd tests/fixtures/cantilever.frd --yield 250 --required-sf 1.5 \
  --inp tests/fixtures/cantilever.inp --exclude-set NFIX --out out
