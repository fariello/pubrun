"""Behavioral unit tests for ``benchmarks/plot.py``."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[1]
_PLOT_PATH = _REPO_ROOT / "benchmarks" / "plot.py"
_TRACKED_SUMMARY_CSV = _REPO_ROOT / "benchmarks" / "data" / "summary.csv"
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_EXPECTED_PNGS = (
    "overhead-startup.png",
    "overhead-feature.png",
    "overhead-hotpath.png",
)


def _load_plot_module() -> Any:
    """Load ``benchmarks/plot.py`` by file path because ``benchmarks/`` is not a package."""
    spec = importlib.util.spec_from_file_location("_pubrun_bench_plot", _PLOT_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_fnum_parses_numbers_and_rejects_blank_invalid_and_none() -> None:
    plot = _load_plot_module()
    assert plot._fnum("1.5") == 1.5
    assert plot._fnum("") is None
    assert plot._fnum("abc") is None
    assert plot._fnum(None) is None


def test_main_renders_synthetic_csv_pngs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    pytest.importorskip("matplotlib")
    plot = _load_plot_module()

    csv_path = tmp_path / "synthetic.csv"
    csv_path.write_text(
        "group,scenario,overhead_ms\n"
        "startup,import-auto,12.5\n"
        "startup,import-auto,17.5\n"
        "feature,feature-git,25.0\n"
        "hotpath,hotpath-open,8.25\n",
        encoding="utf-8",
    )
    out_dir = tmp_path / "out"
    monkeypatch.setattr(sys, "argv", ["plot.py", str(csv_path), "--out", str(out_dir)])

    plot.main()

    stderr = capsys.readouterr().err
    assert "Wrote:" in stderr
    for filename in _EXPECTED_PNGS:
        png = out_dir / filename
        assert png.is_file(), f"missing {filename}"
        data = png.read_bytes()
        assert len(data) > len(_PNG_SIGNATURE)
        assert data.startswith(_PNG_SIGNATURE)


def test_main_renders_tracked_summary_csv_from_any_working_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    pytest.importorskip("matplotlib")
    plot = _load_plot_module()

    assert _TRACKED_SUMMARY_CSV.is_file()
    out_dir = tmp_path / "out_tracked"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        sys, "argv", ["plot.py", str(_TRACKED_SUMMARY_CSV), "--out", str(out_dir)]
    )

    plot.main()

    stderr = capsys.readouterr().err
    assert "Wrote:" in stderr
    for filename in _EXPECTED_PNGS:
        png = out_dir / filename
        assert png.is_file(), f"missing {filename}"
        data = png.read_bytes()
        assert len(data) > len(_PNG_SIGNATURE)
        assert data.startswith(_PNG_SIGNATURE)


def test_plot_group_returns_none_without_matplotlib_when_no_numeric_rows(
    tmp_path: Path,
) -> None:
    plot = _load_plot_module()
    rows = [
        {"group": "startup", "scenario": "s1", "overhead_ms": ""},
        {"group": "startup", "scenario": "s2", "overhead_ms": "not-a-number"},
        {"group": "feature", "scenario": "f1", "overhead_ms": "5.0"},
    ]
    result = plot.plot_group(None, rows, "startup", tmp_path)
    assert result is None
    assert list(tmp_path.iterdir()) == []


def test_main_reports_no_plottable_rows_and_writes_no_png(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    pytest.importorskip("matplotlib")
    plot = _load_plot_module()

    csv_path = tmp_path / "unplottable.csv"
    csv_path.write_text(
        "group,scenario,overhead_ms\n"
        "startup,baseline-noop,\n"
        "feature,feature-baseline,not-a-number\n"
        "hotpath,hotpath-baseline,\n",
        encoding="utf-8",
    )
    out_dir = tmp_path / "out_empty"
    monkeypatch.setattr(sys, "argv", ["plot.py", str(csv_path), "--out", str(out_dir)])

    plot.main()

    stderr = capsys.readouterr().err
    assert "No plottable rows found in the CSV." in stderr
    assert list(out_dir.glob("*.png")) == []


def test_main_exits_1_when_csv_does_not_exist(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    plot = _load_plot_module()
    missing_csv = tmp_path / "does_not_exist.csv"
    out_dir = tmp_path / "out_missing"
    monkeypatch.setattr(sys, "argv", ["plot.py", str(missing_csv), "--out", str(out_dir)])

    with pytest.raises(SystemExit) as exc_info:
        plot.main()

    assert exc_info.value.code == 1
    assert "No such CSV" in capsys.readouterr().err


def test_main_exits_2_when_matplotlib_cannot_be_imported(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    plot = _load_plot_module()
    csv_path = tmp_path / "present.csv"
    csv_path.write_text("group,scenario,overhead_ms\nstartup,s1,1.0\n", encoding="utf-8")
    out_dir = tmp_path / "out_nompl"

    monkeypatch.setitem(sys.modules, "matplotlib", None)
    monkeypatch.setattr(sys, "argv", ["plot.py", str(csv_path), "--out", str(out_dir)])

    with pytest.raises(SystemExit) as exc_info:
        plot.main()

    assert exc_info.value.code == 2
    assert "matplotlib is required for plotting" in capsys.readouterr().err
