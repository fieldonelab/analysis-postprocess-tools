import numpy as np
import pytest

from apost.cli import main
from apost.csvreport import column_stats, make_csv_report, read_csv


def _write(p, text):
    p.write_text(text, encoding="utf-8"); return p


def test_read_and_stats(tmp_path):
    p = _write(tmp_path / "a.csv", "x,y\n0,1\n1,5\n2,3\n")
    t = read_csv(p)
    r = column_stats(t, "x", ["y"], {"y": 6.0})[0]
    assert r["max"] == 5 and r["x_at_max"] == 1 and r["ok"] and r["margin"] == pytest.approx(6 / 5 - 1)
    assert not column_stats(t, "x", ["y"], {"y": 4.0})[0]["ok"]


def test_read_errors(tmp_path):
    with pytest.raises(ValueError, match="열 수"):
        read_csv(_write(tmp_path / "b.csv", "x,y\n0,1,2\n1,2,3\n"))
    with pytest.raises(ValueError, match="숫자가 아닌"):
        read_csv(_write(tmp_path / "c.csv", "x,y\n0,1\n1,abc\n"))
    with pytest.raises(ValueError, match="중복"):
        read_csv(_write(tmp_path / "d.csv", "x,x\n0,1\n"))
    with pytest.raises(KeyError, match="zz"):
        make_csv_report(_write(tmp_path / "e.csv", "x,y\n0,1\n1,2\n"), "x", ["zz"], tmp_path / "o")


def test_cli_csv_fake_sweep(tmp_path, capsys):
    import runpy, sys
    gen = runpy.run_path(str(__import__("pathlib").Path(__file__).parent.parent / "tools" / "gen_fake_sweep.py"))
    d = gen["make"]()
    assert d.shape == (19, 4) and np.array_equal(d, gen["make"]())   # 씨앗 고정 → 재현
    csv = tmp_path / "s.csv"
    np.savetxt(csv, d, delimiter=",", header="thickness_mm,max_stress_MPa,max_defl_mm,mass_kg", comments="")
    out = tmp_path / "o"
    assert main(["csv", str(csv), "--x", "thickness_mm", "--limit", "max_stress_MPa=250", "--out", str(out)]) == 0
    md = (out / "summary_csv.md").read_text(encoding="utf-8")
    assert "max_stress_MPa" in md and "**초과**" in md          # 얇은 두께에서 응력 초과
    assert (out / "csv_columns.png").stat().st_size > 5000 and (out / "csv_stats.csv").exists()
    with pytest.raises(SystemExit):
        main(["csv", str(csv), "--x", "thickness_mm", "--limit", "oops", "--out", str(out)])
