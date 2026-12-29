"""가짜(합성) 설계 스윕 CSV 생성 — 판 두께를 바꿔 가며 해석한 것처럼 보이는 자료. 실제 해석 결과가 아니다.

최대 응력 ∝ 1/t², 최대 처짐 ∝ 1/t³, 질량 ∝ t 에 난수 잡음(씨앗 고정)을 섞었다.
사용: python tools/gen_fake_sweep.py examples/fake_sweep.csv
"""
import sys

import numpy as np


def make(n=19, seed=0):
    rng = np.random.default_rng(seed)
    t = np.linspace(2.0, 11.0, n)                       # 두께 [mm]
    stress = 480.0 * (4.0 / t) ** 2 * (1 + 0.02 * rng.standard_normal(n))     # [MPa]
    defl = 3.2 * (4.0 / t) ** 3 * (1 + 0.02 * rng.standard_normal(n))         # [mm]
    mass = 0.62 * t * (1 + 0.005 * rng.standard_normal(n))                    # [kg]
    return np.column_stack([t, stress, defl, mass])


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "examples/fake_sweep.csv"
    np.savetxt(out, make(), delimiter=",", header="thickness_mm,max_stress_MPa,max_defl_mm,mass_kg", comments="", fmt="%.4f")
    print("wrote", out)
