# 시험 자료의 출처

| 파일 | 출처 | 라이선스 |
|---|---|---|
| `forceCoeffs.dat` | [fieldonelab/simulation-cases](https://github.com/fieldonelab/simulation-cases) `ahmed-body/results/forceCoeffs.dat` — OpenFOAM 11 `forceCoeffs` 함수 객체의 실제 출력(Ahmed body, 187만 셀, 2000회). 그대로 복사(수정 없음) | 그림·문서 CC BY 4.0, 출처 「필드원랩 (Field One Lab)」 |
| `cantilever.inp` | `tools/gen_cantilever.py` 가 만든 입력(직육면체 외팔보, 20절점 육면체 40개, 가짜 치수·하중) | MIT |
| `cantilever.frd`, `cantilever.dat`, `cantilever.log` | 위 입력을 **CalculiX 2.21**(Ubuntu 24.04 `calculix-ccx` 패키지, Docker 이미지 `fol-ccx`)로 한 번 돌린 **결과 파일** (2026-12-28). 해석기 코드는 이 저장소에 없다 | 결과 데이터(MIT 로 제공) |

외팔보 기준값(보 이론, mm·N·MPa): L=100, b=h=10, P=100 N → I=833.33 mm⁴, x=50 mm 윗면 σ=30 MPa, 끝단 처짐 0.1905 mm. 시험이 이 값과 맞춰 본다.
