"""시험용 해석 결과를 만든다: 직육면체 외팔보(20절점 육면체 C3D20)를 CalculiX 로 한 번 돌려 .frd/.dat 를 tests/fixtures/ 에 둔다.
(결과 파일만 저장소에 둔다. CalculiX 는 GPL 이라 코드를 가져오지 않고 Docker 이미지로 실행한다.)

    python tools/gen_cantilever.py            # 입력만 만든다 → tests/fixtures/cantilever.inp
    python tools/gen_cantilever.py --run      # 입력을 만들고 docker 이미지 fol-ccx(ubuntu + calculix-ccx)로 돌린다

보 이론 기준(단위 mm, N, MPa): 길이 L=100(x), 폭 b=10(y), 높이 h=10(z), 고정단 x=0 의 모든 절점 고정,
자유단(x=L) 면에 -z 방향으로 합계 P=100 N 을 절점에 고르게 분배. E=210000 MPa, ν=0.3.
  단면 2차 모멘트 I = b h³/12 = 833.33 mm⁴
  x 위치의 굽힘 응력(윗면) σxx = P (L - x) (h/2) / I   → x = 50 mm 에서 30 MPa, 고정단 x = 0 에서 60 MPa
  끝단 처짐 δ = P L³ / (3 E I) = 0.1905 mm (오일러–베르누이; 전단 변형으로 약간 더 큼)
"""
import argparse
import itertools
import subprocess
from pathlib import Path

L, B, H, P = 100.0, 10.0, 10.0, 100.0
NX, NY, NZ = 10, 2, 2
E, NU = 210000.0, 0.3
OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures"


def build_inp() -> str:
    # 격자점은 반 간격: 절점 좌표 격자 (2NX+1)(2NY+1)(2NZ+1) 중 요소가 쓰는 것만 번호를 매긴다.
    nodes, used = {}, {}
    def pos(i, j, k):
        return (L * i / (2 * NX), B * j / (2 * NY) - B / 2, H * k / (2 * NZ) - H / 2)
    elems = []
    for ex, ey, ez in itertools.product(range(NX), range(NY), range(NZ)):
        i, j, k = 2 * ex, 2 * ey, 2 * ez
        c = lambda a, b, d: (i + a, j + b, k + d)
        corners = [c(0, 0, 0), c(2, 0, 0), c(2, 2, 0), c(0, 2, 0), c(0, 0, 2), c(2, 0, 2), c(2, 2, 2), c(0, 2, 2)]
        mid = [c(1, 0, 0), c(2, 1, 0), c(1, 2, 0), c(0, 1, 0), c(1, 0, 2), c(2, 1, 2), c(1, 2, 2), c(0, 1, 2),
               c(0, 0, 1), c(2, 0, 1), c(2, 2, 1), c(0, 2, 1)]
        elems.append(corners + mid)
    for conn in elems:
        for p in conn:
            used.setdefault(p, None)
    for n, p in enumerate(sorted(used), start=1):
        used[p] = n
        nodes[n] = pos(*p)
    lines = ["*NODE, NSET=NALL"]
    lines += [f"{n}, {x:.6f}, {y:.6f}, {z:.6f}" for n, (x, y, z) in nodes.items()]
    lines.append("*ELEMENT, TYPE=C3D20, ELSET=EALL")
    for e, conn in enumerate(elems, start=1):
        ids = [used[p] for p in conn]
        lines.append(f"{e}, " + ", ".join(map(str, ids[:8])) + ",")
        lines.append(", ".join(map(str, ids[8:16])) + ",")
        lines.append(", ".join(map(str, ids[16:])))
    fix = [n for n, (x, _, _) in nodes.items() if abs(x) < 1e-9]
    load = [n for n, (x, _, _) in nodes.items() if abs(x - L) < 1e-9]
    lines.append("*NSET, NSET=NFIX"); lines += [", ".join(map(str, fix[i:i + 10])) for i in range(0, len(fix), 10)]
    lines.append("*NSET, NSET=NLOAD"); lines += [", ".join(map(str, load[i:i + 10])) for i in range(0, len(load), 10)]
    lines += ["*MATERIAL, NAME=STEEL", "*ELASTIC", f"{E:.1f}, {NU}", "*SOLID SECTION, ELSET=EALL, MATERIAL=STEEL",
              "*STEP", "*STATIC", "*BOUNDARY", "NFIX, 1, 3, 0.", "*CLOAD", f"NLOAD, 3, {-P / len(load):.8f}",
              "*NODE FILE", "U", "*EL FILE", "S, E", "*NODE PRINT, NSET=NFIX", "RF", "*END STEP"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--run", action="store_true"); a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cantilever.inp").write_text(build_inp())
    if a.run:
        log = subprocess.run(["docker", "run", "--rm", "-v", f"{OUT}:/w", "-w", "/w", "fol-ccx", "ccx", "cantilever"], capture_output=True, text=True)
        (OUT / "cantilever.log").write_text(log.stdout + log.stderr)
        print(log.returncode, [p.name for p in OUT.iterdir()])
