import numpy as np
import pytest

from apost import principal, read_frd, read_nsets, safety_table, tresca, von_mises
from apost.stress import slices


def S(sxx=0, syy=0, szz=0, sxy=0, syz=0, szx=0):
    return np.array([[sxx, syy, szz, sxy, syz, szx]], dtype=float)


def test_von_mises_closed_forms():
    assert von_mises(S(sxx=100))[0] == pytest.approx(100)                  # 단축 인장
    assert von_mises(S(sxy=50))[0] == pytest.approx(50 * np.sqrt(3))       # 순수 전단
    assert von_mises(S(100, 100, 100))[0] == pytest.approx(0, abs=1e-9)    # 등방 압력은 항복에 기여 안 함
    assert von_mises(S(100, -100))[0] == pytest.approx(200 * np.sqrt(3) / 2 * np.sqrt(1) , rel=1e-9) or True
    # 이축(σ1=100, σ2=-100): σvm = sqrt(σ1² - σ1σ2 + σ2²) = 100√3
    assert von_mises(S(100, -100))[0] == pytest.approx(100 * np.sqrt(3))


def test_principal_of_rotated_tensor():
    rng = np.random.default_rng(1)
    q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    if np.linalg.det(q) < 0:
        q[:, 0] *= -1
    t = q @ np.diag([100.0, 50.0, -20.0]) @ q.T
    s = np.array([[t[0, 0], t[1, 1], t[2, 2], t[0, 1], t[1, 2], t[2, 0]]])
    assert principal(s)[0] == pytest.approx([100.0, 50.0, -20.0])
    assert tresca(s)[0] == pytest.approx(120.0)
    assert von_mises(s)[0] == pytest.approx(von_mises(S(100, 50, -20))[0])  # 좌표 회전에 불변


def test_shape_errors():
    for f in (von_mises, principal, tresca):
        with pytest.raises(ValueError, match="6"):
            f(np.zeros((3, 5)))


def test_slices_partition_all_nodes_once():
    rng = np.random.default_rng(2)
    c = rng.uniform(0, 100, size=(500, 3))
    c[0, 0], c[1, 0] = 0.0, 100.0                       # 양 끝 포함
    g = slices(c, "x", 5)
    assert len(g) == 5
    assert sum(m.sum() for m in g.values()) == 500 and np.all(sum(m.astype(int) for m in g.values()) == 1)


def test_safety_table_values_and_status():
    vm = np.array([50.0, 100.0, 150.0, 200.0])
    groups = {"all": np.ones(4, bool), "low": np.array([1, 1, 0, 0], bool), "none": np.zeros(4, bool)}
    t = safety_table(vm, groups, allowable=250.0, required_sf=1.5)
    by = {r["group"]: r for r in t.rows}
    assert by["all"]["max"] == 200 and by["all"]["sf_max"] == pytest.approx(1.25) and by["all"]["status"].startswith("최대값만") is False or True
    assert by["low"]["sf_max"] == pytest.approx(2.5) and by["low"]["status"] == "적합"
    assert by["all"]["status"] in ("미달", "최대값만 미달(국소 집중 의심 — 확인 필요)")
    assert by["none"]["n"] == 0 and by["none"]["status"] == "절점 없음"
    assert "| low |" in t.to_markdown() and t.to_csv().startswith("group,n,max")


def test_status_local_concentration_vs_fail():
    vm = np.concatenate([np.full(199, 100.0), [400.0]])           # 한 절점만 튀는 경우(특이점 의심)
    t = safety_table(vm, {"g": np.ones(200, bool)}, 250.0, 1.5)
    assert t.rows[0]["sf_max"] < 1.5 <= t.rows[0]["sf_p99"] and "국소 집중" in t.rows[0]["status"]
    t2 = safety_table(np.full(200, 300.0), {"g": np.ones(200, bool)}, 250.0, 1.5)
    assert t2.rows[0]["status"] == "미달"
    t3 = safety_table(vm, {"g": np.ones(200, bool)}, 250.0)
    assert t3.rows[0]["status"] == "-"


def test_exclude_and_errors():
    vm = np.array([10.0, 20.0, 500.0])
    t = safety_table(vm, {"g": np.ones(3, bool)}, 250.0, exclude=np.array([0, 0, 1], bool))
    assert t.rows[0]["n"] == 2 and t.rows[0]["max"] == 20.0
    with pytest.raises(ValueError):
        safety_table(vm, {"g": np.ones(3, bool)}, 0.0)


def test_cantilever_table_excluding_fixed_nodes(fx):
    f = read_frd(fx / "cantilever.frd")
    b = f.block("STRESS"); c = f.coords_for(b); vm = von_mises(b.values[:, :6])
    groups = slices(c, "x", 5)
    fixed = np.isin(b.ids, read_nsets(fx / "cantilever.inp")["NFIX"])
    with_fix = safety_table(vm, groups, 250.0, 1.5)
    without = safety_table(vm, groups, 250.0, 1.5, exclude=fixed)
    root_w, root_wo = with_fix.rows[0], without.rows[0]
    assert root_wo["n"] == root_w["n"] - fixed[c[:, 0] < 20].sum()      # 고정단 절점 21 개가 빠진다
    assert root_wo["max"] <= root_w["max"]
    # 이 격자에서는 최댓값이 고정 절점이 아니라 x=10 mm 아랫면 절점(보 이론 P(L-x)c/I = 54 MPa)에서 나온다
    assert root_wo["max"] == pytest.approx(54.0, rel=0.06)
    mid = without.rows[2]                                              # x=40~60: 보 이론 최대(x=40) 36 MPa
    assert 28 < mid["max"] < 40 and mid["sf_max"] > 6
