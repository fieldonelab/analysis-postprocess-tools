import numpy as np
import pytest

from apost import convergence, effective_sample_size, read_force_coeffs, running_mean, window_stats


def test_real_force_coeffs_reproduces_published_numbers(fx):
    """simulation-cases/ahmed-body README: 마지막 500회(10회 간격 50행) Cd = 0.306 ± 0.007 (실험 0.285 대비 +7.3 %)."""
    fc = read_force_coeffs(fx / "forceCoeffs.dat")
    assert fc.names == ["Cm", "Cd", "Cl", "Cl(f)", "Cl(r)"]
    assert fc.header["magUInf"] == 40.0 and fc.header["lRef"] == 1.044 and fc.header["Aref"] == 0.056
    assert fc.time[0] == 0 and fc.time[-1] == 2000 and len(fc.time) == 201
    st = window_stats(fc["Cd"], 50)
    assert round(st["mean"], 3) == 0.306 and round(st["std"], 3) == 0.007
    assert st["mean"] / 0.285 - 1 == pytest.approx(0.073, abs=0.002)


def test_real_data_convergence_verdict(fx):
    fc = read_force_coeffs(fx / "forceCoeffs.dat")
    cv = convergence(fc.time, fc["Cd"], 50, tol=0.01)
    assert cv["converged"] and cv["rel_change"] < 0.01
    assert 0.05 < cv["rel_band"] < 0.12             # 마지막 창 안의 요동 폭은 약 8 % — 정직하게 보고해야 함
    assert cv["n_eff"] < 30 and cv["sem"] > 0       # 요동이 자기상관이 커서 유효 표본이 훨씬 적다
    # 더 엄격한 기준이면 수렴 안 됨으로 판정
    strict = convergence(fc.time, fc["Cd"], 50, tol=0.002)
    assert not strict["converged"] and strict["reasons"]


def test_early_window_is_not_converged(fx):
    fc = read_force_coeffs(fx / "forceCoeffs.dat")
    early = convergence(fc.time[:40], fc["Cd"][:40], 10, tol=0.01)   # 400 회까지만 본 경우: 아직 내려가는 중
    assert not early["converged"] and early["rel_drift"] < -0.03


def test_window_stats_and_errors():
    x = np.arange(10.0)
    assert window_stats(x, 4) == dict(n=4, mean=7.5, std=pytest.approx(np.std([6, 7, 8, 9])), min=6.0, max=9.0)
    for n in (0, 11):
        with pytest.raises(ValueError):
            window_stats(x, n)


def test_running_mean():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert np.allclose(running_mean(x, 3), [1.0, 1.5, 2.0, 3.0, 4.0])
    assert np.allclose(running_mean(x, 1), x)


def test_convergence_synthetic_cases():
    t = np.arange(400.0)
    flat = 0.3 + 0.001 * np.sin(t)
    assert convergence(t, flat, 100)["converged"]
    ramp = 0.3 + 0.0005 * t                      # 계속 흐르는 이력
    c = convergence(t, ramp, 100)
    assert not c["converged"] and any("흐름" in r or "다름" in r for r in c["reasons"])
    step = np.where(t < 250, 0.5, 0.3)           # 마지막 두 창이 다름
    c2 = convergence(t, step, 100)
    assert not c2["converged"] and c2["rel_change"] > 0.1
    with pytest.raises(ValueError):
        convergence(t[:150], flat[:150], 100)
    with pytest.raises(ValueError):
        convergence(t, np.zeros(400), 100)


def test_effective_sample_size_matches_ar1_theory():
    rng = np.random.default_rng(0)
    n, phi = 20000, 0.9
    e = rng.normal(size=n)
    x = np.empty(n); x[0] = e[0]
    for i in range(1, n):
        x[i] = phi * x[i - 1] + e[i]
    theory = n * (1 - phi) / (1 + phi)           # ≈ 1053
    assert effective_sample_size(x) == pytest.approx(theory, rel=0.35)
    assert effective_sample_size(rng.normal(size=n)) == pytest.approx(n, rel=0.1)
    assert effective_sample_size(np.ones(50)) == 50


def test_read_errors(tmp_path):
    p = tmp_path / "bad.dat"
    p.write_text("# Force coefficients\n1 2 3\n")
    with pytest.raises(ValueError, match="열 이름"):
        read_force_coeffs(p)
    p.write_text("# Time Cd\n1 2\n2 3 4\n")
    with pytest.raises(ValueError, match="열 수"):
        read_force_coeffs(p)
    p.write_text("# Time Cd\n1 abc\n")
    with pytest.raises(ValueError, match="숫자 행"):
        read_force_coeffs(p)
    p.write_text("# Time Cd\n")
    with pytest.raises(ValueError, match="데이터 행"):
        read_force_coeffs(p)
    with pytest.raises(KeyError, match="열 'Cx'"):
        fc = read_force_coeffs(next(iter([__import__("pathlib").Path(__file__).parent / "fixtures" / "forceCoeffs.dat"])))
        fc["Cx"]


def test_verdict_depends_on_window_so_report_it_with_sensitivity(fx):
    """같은 이력도 끊는 지점·창에 따라 판정이 갈린다(예: 1000회 시점 창 10 은 통과, 1500회 시점은 탈락).
    그래서 보고서는 판정 하나가 아니라 창 크기별 평균(민감도 그림)을 함께 낸다."""
    fc = read_force_coeffs(fx / "forceCoeffs.dat")
    ok = convergence(fc.time[:100], fc["Cd"][:100], 10)
    no = convergence(fc.time[:150], fc["Cd"][:150], 10)
    assert ok["converged"] and not no["converged"]
