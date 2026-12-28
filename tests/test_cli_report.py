import json

import pytest

from apost.cli import main


def test_cli_forces_text_and_json(fx, capsys):
    assert main(["forces", str(fx / "forceCoeffs.dat"), "--ref", "0.285"]) == 0
    out = capsys.readouterr().out
    assert "0.3059" in out and "판정: 수렴" in out and "+7.3%" in out
    assert main(["forces", str(fx / "forceCoeffs.dat"), "--json", "--col", "Cl"]) == 0
    j = json.loads(capsys.readouterr().out)
    assert j["column"] == "Cl" and j["window"] == 50 and "mean" in j


def test_cli_forces_unknown_column(fx):
    with pytest.raises(KeyError, match="Cx"):
        main(["forces", str(fx / "forceCoeffs.dat"), "--col", "Cx"])


def test_cli_stress_table(fx, capsys):
    assert main(["stress", str(fx / "cantilever.frd"), "--yield", "250", "--required-sf", "1.5", "--inp", str(fx / "cantilever.inp"), "--exclude-set", "NFIX"]) == 0
    out = capsys.readouterr().out
    assert out.count("| x=") == 5 and "| 전체 |" in out and "적합" in out


def test_cli_stress_errors(fx):
    with pytest.raises(SystemExit):
        main(["stress", str(fx / "cantilever.frd"), "--yield", "250", "--exclude-set", "NFIX"])           # --inp 없음
    with pytest.raises(SystemExit):
        main(["stress", str(fx / "cantilever.frd"), "--yield", "250", "--inp", str(fx / "cantilever.inp"), "--exclude-set", "NOPE"])
    with pytest.raises(SystemExit):
        main(["stress", str(fx / "cantilever.frd")])                                                       # --yield 필수


def test_report_writes_figures_and_summary(fx, tmp_path, capsys):
    out = tmp_path / "out"
    assert main(["report", "--foam", str(fx / "forceCoeffs.dat"), "--ref", "0.285", "--frd", str(fx / "cantilever.frd"), "--yield", "250",
                 "--required-sf", "1.5", "--inp", str(fx / "cantilever.inp"), "--exclude-set", "NFIX", "--out", str(out)]) == 0
    names = {p.name for p in out.iterdir()}
    assert {"Cd_history.png", "Cd_window_sensitivity.png", "stress_overview.png", "safety_factor.png", "summary.md", "stress_table.csv", "Cd_summary.json"} <= names
    for p in out.glob("*.png"):
        assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and p.stat().st_size > 5000
    md = (out / "summary.md").read_text(encoding="utf-8")
    assert "0.3059" in md and "허용응력 250 MPa" in md and "외삽값" in md
    assert (out / "stress_table.csv").read_text().startswith("group,n,max")


def test_report_requires_yield_with_frd(fx, tmp_path):
    with pytest.raises(SystemExit):
        main(["report", "--frd", str(fx / "cantilever.frd"), "--out", str(tmp_path)])
