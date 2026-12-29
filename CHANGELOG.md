# 변경 기록

형식은 [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/)를 따릅니다.

## [0.1.0] - 2026-12-29
### 추가
- OpenFOAM `forceCoeffs.dat` 수렴·평균(자기상관 고려), CalculiX `.frd`/`.dat` 응력·안전율·반력 합, 보고서 그림 일괄(`apost report`).
- `apost csv`: 열 이름이 있는 일반 해석 결과 CSV → 열별 통계·한계 판정·그림·`summary_csv.md`. 합성 스윕 자료 생성기 `tools/gen_fake_sweep.py`.
- CI(py3.10·3.12, 커버리지 보고), README 배지.
