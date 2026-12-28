# 벤치마킹 (2026-12-28)

라이선스는 2026-12-28 에 GitHub API(`gh api repos/…`, `gh search repos`)로 확인했다. **코드는 복사하지 않았다**(CalculiX .frd 읽기·forceCoeffs 읽기·통계는 공개 형식 설명을 보고 직접 작성). 상용 솔버 형식과 회사 자료는 쓰지 않았다.

| 대상 | 라이선스 | 상업 이용 | 관계 |
|---|---|---|---|
| PyVista (`pyvista/pyvista`) | MIT | 가능 | 3차원 결과 시각화·VTK 변환의 사실상 표준. 이 저장소는 **의존하지 않음**(무거움 — matplotlib 만으로 보고서 그림). 3차원 그림이 필요하면 simulation-cases 의 `render_*.py` 방식 |
| meshio (`nschloe/meshio`) | MIT | 가능 | 격자·결과 형식 변환 라이브러리. 참고만 |
| Ofpp (`xu-xianghua/Ofpp`) | MIT | 가능 | OpenFOAM 격자·필드 파서. 힘 계수 이력은 다루지 않아 참고만 |
| ccx2paraview (`calculix/ccx2paraview`) | **GPL-3.0** | 조건부(카피레프트) | .frd → VTK 변환기. **코드를 가져오지 않음**(GPL 섞이는 것을 피하려고 형식 설명만 보고 파서를 새로 작성) |
| foamlib (`gerlero/foamlib`) | **GPL-3.0** | 조건부 | OpenFOAM 케이스 조작. 쓰지 않음 |
| fluidfoam (`fluiddyn/fluidfoam`) | **GPL-3.0** | 조건부 | 쓰지 않음 |
| pycalculix (`spacether/pycalculix`) | Apache-2.0 | 가능 | CalculiX 전·후처리 파이썬 도구. 설계 참고(결과 → 응력 표) |
| OpenFOAM / CalculiX | GPL-3.0 / GPL-2.0+ | — | **해석기 자체는 가져오지 않고** 출력 파일만 읽음(시험 자료는 CalculiX 가 만든 결과 파일) |

## 배운 것과 반영
1. 기존 도구는 대부분 **변환·시각화**가 목적이고, 「힘 계수 이력이 수렴했는가」와 「구역별 안전율 표」는 사용자가 직접 짠다 → 이 저장소의 초점.
2. GPL 도구가 많아 **직접 파서를 작성**(`frd.py`, `foam.py`)하고 의존성을 numpy·matplotlib 로 줄임.
3. 수렴 판정은 잔차가 아니라 관심 양의 이력을 본다. 마지막 창 평균 ± 표준편차에 더해 **자기상관을 고려한 평균의 표준오차**와 **창 크기 민감도 그림**을 낸다(판정 하나에 기대지 않기 위해 — 실제 이력에서 창 위치에 따라 판정이 갈림).
4. 절점 응력은 외삽값이라 구속·하중 절점에서 과장될 수 있어 **최댓값과 p99 를 함께**, 구속 절점 제외 옵션을 둠.

## 쓴 공개 자료
- CalculiX `.frd` 형식: CalculiX GraphiX 사용자 매뉴얼의 「Frd file format」(줄 머리 ` -1`/` -2`/` -3`/` -4`/` -5`, 절점 번호 I10 + 12칸 숫자). 실제 ccx 2.21 출력으로 파서를 확인.
- OpenFOAM `forceCoeffs.dat`: OpenFOAM 11 출력 그대로(simulation-cases 예제).
- 폰미제스·트레스카·주응력: 교과서 공식.

## 확인하지 못한 것
- 다른 OpenFOAM 버전(예: v2xxx, 병렬 재시작으로 헤더가 중복된 파일)의 forceCoeffs.dat 는 시험하지 않았다.
- .frd 의 요소 형식 코드·고차 성분(응력 6개 초과) 처리는 20절점 육면체 한 가지로만 확인했다.
