import numpy as np
import pytest

from apost import read_dat_blocks, read_frd, read_nsets, total_force, von_mises

# 외팔보(단위 mm·N·MPa): L=100, b=h=10, P=100 N, E=210000 → 보 이론
I = 10 * 10**3 / 12
P, L, E = 100.0, 100.0, 210000.0


def test_frd_structure(fx):
    f = read_frd(fx / "cantilever.frd")
    assert len(f.node_ids) == 321 and f.coords.shape == (321, 3) and len(f.elements) == 40
    et, conn = f.elements[1]
    assert et == 4 and len(conn) == 20                      # 20절점 육면체
    assert [b.name for b in f.blocks] == ["DISP", "STRESS", "TOSTRAIN", "ERROR"]
    assert f.block("STRESS").comps == ["SXX", "SYY", "SZZ", "SXY", "SYZ", "SZX"]
    assert f.block("DISP").comps == ["D1", "D2", "D3"]       # ALL(파생 성분)은 저장되지 않음
    assert f.coords[:, 0].min() == 0 and f.coords[:, 0].max() == 100


def test_cantilever_matches_beam_theory(fx):
    f = read_frd(fx / "cantilever.frd")
    d = f.block("DISP")
    tip = d.values[:, 2].min()
    beam = -P * L**3 / (3 * E * I)                          # -0.1905 mm
    assert tip == pytest.approx(beam, rel=0.02)
    s = f.block("STRESS"); c = f.coords_for(s)
    top_mid = (np.abs(c[:, 0] - 50) < 1e-6) & (np.abs(c[:, 2] - 5) < 1e-6)
    expected = P * (L - 50) * 5 / I                          # 30 MPa
    assert top_mid.sum() == 5
    assert s["SXX"][top_mid] == pytest.approx(expected, rel=0.01)
    assert von_mises(s.values[:, :6])[top_mid] == pytest.approx(expected, rel=0.01)   # 윗면은 전단 0 → σvm = σxx
    # 고정단에서는 구속 때문에 보 이론(60 MPa)보다 크다 — 그래서 구속 절점은 따로 다룬다
    root = (np.abs(c[:, 0]) < 1e-6) & (np.abs(c[:, 2] + 5) < 1e-6)
    assert np.abs(s["SXX"][root]).max() > 1.1 * P * L * 5 / I


def test_dat_reaction_sums_to_applied_load(fx):
    blocks = read_dat_blocks(fx / "cantilever.dat")
    assert len(blocks) == 1 and blocks[0]["set"] == "NFIX" and blocks[0]["time"] == 1.0 and blocks[0]["rows"].shape == (21, 4)
    r = total_force(blocks[0])
    assert r[2] == pytest.approx(P, rel=1e-5) and abs(r[0]) < 1e-6 and abs(r[1]) < 1e-6   # 반력 = 하중(+z), 힘 평형


def test_dat_non_force_block_rejected():
    with pytest.raises(ValueError):
        total_force(dict(title="displacements (vx,vy,vz)", rows=np.zeros((1, 4))))


def test_inp_nsets_match_dat_rows(fx):
    sets = read_nsets(fx / "cantilever.inp")
    assert {"NALL", "NFIX", "NLOAD"} <= set(sets)
    assert len(sets["NALL"]) == 321 and len(sets["NFIX"]) == 21 and len(sets["NLOAD"]) == 21
    rows = read_dat_blocks(fx / "cantilever.dat")[0]["rows"][:, 0].astype(int)
    assert sorted(rows) == sets["NFIX"]


def test_frd_parses_concatenated_negative_numbers(tmp_path):
    text = ("    1C\n    2C                             2                                     1\n"
            " -1         1 0.00000E+00-5.00000E+00-5.00000E+00\n -1         2 1.00000E+00 2.00000E+00 3.00000E+00\n -3\n"
            "    1PSTEP                         1           1           1          \n"
            "  100CL  101 2.500000000           2                     0    1           1\n"
            " -4  STRESS      6    1\n -5  SXX         1    4    1    1\n -5  SYY         1    4    2    2\n -5  SZZ         1    4    3    3\n"
            " -5  SXY         1    4    1    2\n -5  SYZ         1    4    2    3\n -5  SZX         1    4    3    1\n"
            " -1         1-6.98270E+01-2.99263E+01-2.99263E+01-9.55926E+00 1.63391E-07-1.25971E+00\n"
            " -1         2 1.00000E+00 2.00000E+00 3.00000E+00 4.00000E+00 5.00000E+00 6.00000E+00\n -3\n 9999\n")
    p = tmp_path / "t.frd"; p.write_text(text)
    f = read_frd(p)
    b = f.block("STRESS")
    assert b.time == 2.5 and b.values.shape == (2, 6)
    assert b.values[0].tolist() == pytest.approx([-69.827, -29.9263, -29.9263, -9.55926, 1.63391e-07, -1.25971])
    assert f.coords[0].tolist() == [0.0, -5.0, -5.0]


def test_frd_errors(tmp_path, fx):
    p = tmp_path / "x.frd"; p.write_text("hello\n")
    with pytest.raises(ValueError, match="절점 좌표"):
        read_frd(p)
    f = read_frd(fx / "cantilever.frd")
    with pytest.raises(KeyError, match="FORC"):
        f.block("FORC")
