[English](README.en.md) | [한국어](README.md)

# analysis-postprocess-tools (`apost`)

[저장소 구조도](docs/구조도.md)

[![test](https://github.com/fieldonelab/analysis-postprocess-tools/actions/workflows/test.yml/badge.svg)](https://github.com/fieldonelab/analysis-postprocess-tools/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)

공개 해석 결과를 **보고서에 쓸 수 있는 숫자와 그림**으로 바꾸는 Python 후처리 도구입니다. 입력은 오픈소스 솔버의 출력 — OpenFOAM `forceCoeffs.dat`, CalculiX `.frd`/`.dat`(`simulation-cases` 예제 형식) — 이며 상용 솔버 형식은 다루지 않습니다.

> 필드원랩이 직접 만든 **견본**입니다. 허용응력·요구 안전율은 사용자가 정하는 값이며 이 저장소에 재료 데이터는 없습니다.

| 기능 | 명령 / 함수 | 무엇을 내나 |
|---|---|---|
| 힘 계수 수렴·평균 | `apost forces` · `read_force_coeffs` `window_stats` `convergence` | 마지막 N 행 평균 ± 표준편차, 직전 창과의 차이·창 안 흐름·요동 폭, **자기상관을 고려한 평균의 표준오차**, 기준값 대비 % |
| 응력 추출·안전율 표 | `apost stress` · `read_frd` `von_mises` `safety_table` | 폰미제스·주응력·트레스카, 좌표 구간별 최대·p99·평균, 안전율 = 허용응력 / σvm, 판정 |
| 보고서 그림 일괄 | `apost report` | 계수 이력+이동 평균+평균 창, 창 크기 민감도, 응력 분포(투영)·누적분포, 구역별 안전율 막대, `summary.md`·CSV |
| **일반 CSV → 보고서** | `apost csv` · `read_csv` `column_stats` | 열 이름이 있는 숫자 CSV(설계 스윕 등)의 열별 최소·최대·평균·p95, 한계값 판정·여유, 열별 그래프, `summary_csv.md` |
| 반력 합 | `read_dat_blocks` `total_force` | `*NODE PRINT` 반력의 합(힘 평형 확인) |

## 시험으로 확인한 것 (pytest 33개 = 기존 30개 + CSV 보고서 3개, CI 에서 커버리지 보고)
- **실제 OpenFOAM 출력**(simulation-cases 의 Ahmed body `forceCoeffs.dat`)에서 마지막 500회 Cd = **0.3059 ± 0.0066** → 그 저장소 README 의 「0.306 ± 0.007, 실험 0.285 대비 +7.3 %」와 일치.
- **실제 CalculiX 2.21 출력**(직육면체 외팔보, 20절점 육면체 40개)이 보 이론과 맞음: x=50 mm 윗면 σxx **29.996 MPa**(이론 30), 끝단 처짐 0.1891 mm(이론 0.1905, −0.7 %), 반력 합 99.99998 N(하중 100 N).
- 폰미제스·주응력·트레스카의 닫힌 식(단축·순수 전단·등방·회전 불변), 안전율 판정 분기, 파서 오류 메시지, CLI·보고서 산출물.

## 써 보기

**3줄 재현** (예제 데이터는 합성 자료 — 실제 해석 결과가 아님)

```sh
pip install -e ".[dev]" && pytest -q --cov=apost
python tools/gen_fake_sweep.py            # examples/fake_sweep.csv (가짜 두께 스윕, 씨앗 고정)
apost csv examples/fake_sweep.csv --x thickness_mm --limit max_stress_MPa=250 --limit max_defl_mm=3 --out out_csv
```

![가짜 스윕 CSV 보고서 그림](figures/csv_columns_fake_sweep.png)

위 그림은 `tools/gen_fake_sweep.py` 가 만든 **합성 자료**(응력 ∝ 1/t², 처짐 ∝ 1/t³)로 그렸고, 한계값 250 MPa·3 mm 은 예시로 가정한 값입니다. 한계 판정은 `최대 ≤ 한계` 이며 여유 = 한계/최대 − 1 입니다.

전체 흐름(솔버 형식):
```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]" && pytest -q
sh examples/run_examples.sh        # tests/fixtures 자료로 전체 흐름(허용응력 250 MPa 은 예시 가정값)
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

![Cd 이력](figures/Cd_history.png)
![응력 분포](figures/stress_overview.png)

## 한계 — 꼭 읽으세요
- **수렴 판정은 창 설정에 민감합니다.** 같은 Ahmed body 이력도 1000회 시점·창 10 개는 통과, 1500회 시점은 탈락합니다(시험 `test_verdict_depends_on_window...`). 판정 하나에 기대지 말고 창 크기 민감도 그림과 요동 폭을 함께 보세요. 잔차 수렴은 다루지 않습니다.
- 안전율은 **폰미제스 정적 항복 기준**(연성 재료)만입니다. 피로·좌굴·접촉·용접·체결부는 다루지 않습니다.
- 절점 응력은 요소 응력의 외삽값이라 구속·하중 절점 부근에서 과장될 수 있어 p99 와 구속 절점 제외 옵션을 둡니다. 특이점이 의심되면 격자를 세밀하게 해 확인해야 하며, 이 도구가 대신 판단하지 않습니다.
- 격자 수렴·검증 자체는 하지 않습니다(결과 파일을 읽을 뿐). 그림의 응력 분포는 두 좌표축으로의 **투영**이라 3차원 형상 시각화가 아닙니다.
- 다른 OpenFOAM 버전·병렬 재시작 파일, 20절점 육면체 외 요소의 .frd 는 시험하지 않았습니다.

## 구성
`src/apost/` — `foam.py`(forceCoeffs·통계) · `frd.py`(CalculiX .frd) · `dat.py`(.dat 반력) · `inp.py`(절점 집합) · `stress.py`(응력·안전율) · `report.py`(그림) · `cli.py`. 시험 자료의 출처: [tests/fixtures/README.md](tests/fixtures/README.md). 시험 자료 생성: `tools/gen_cantilever.py`. 벤치마킹·라이선스: [docs/benchmark.md](docs/benchmark.md).

## 라이선스
코드 [MIT](LICENSE)(적용 범위 안내: [NOTICE](NOTICE)). `tests/fixtures/forceCoeffs.dat` 는 simulation-cases 의 결과 파일(CC BY 4.0, 출처 필드원랩). 문의: contact@fieldonelab.com · https://fieldonelab.com

한국어 README를 고치면 README.en.md도 함께 고칩니다.
