"""Deterministic fixture tests for package identity resolution, caching, and edge cases."""
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys
import sysconfig
import threading
import types
from typing import Dict, Iterable, List, Optional

import pytest

import pubrun.capture.packages as pkgs


@pytest.fixture(autouse=True)
def _clean_package_cache():
    """Ensure every test starts and ends with a clean distribution index cache."""
    pkgs.invalidate_package_cache()
    yield
    pkgs.invalidate_package_cache()


def _write_dist(
    base_dir: Path,
    dist_name: str,
    version: str = "1.0.0",
    *,
    top_levels: Optional[Iterable[str]] = None,
    files: Optional[Dict[str, str]] = None,
    requires: Optional[Iterable[str]] = None,
    direct_url: Optional[str] = None,
    record_entries: Optional[Iterable[str]] = None,
    include_name_header: bool = True,
    write_record: bool = True,
) -> Path:
    """Create a PEP 376 ``.dist-info`` directory and module files under ``base_dir``."""
    base_dir.mkdir(parents=True, exist_ok=True)
    dist_dir_name = f"{dist_name.replace('-', '_')}-{version}.dist-info"
    dist_dir = base_dir / dist_dir_name
    dist_dir.mkdir(parents=True, exist_ok=True)

    meta_lines = ["Metadata-Version: 2.1"]
    if include_name_header:
        meta_lines.append(f"Name: {dist_name}")
    meta_lines.append(f"Version: {version}")
    for req in requires or ():
        meta_lines.append(f"Requires-Dist: {req}")
    (dist_dir / "METADATA").write_text("\n".join(meta_lines) + "\n", encoding="utf-8")

    records: List[str] = [f"{dist_dir_name}/METADATA,,"]

    if top_levels is not None:
        top_text = "\n".join(top_levels) + ("\n" if top_levels else "")
        (dist_dir / "top_level.txt").write_text(top_text, encoding="utf-8")
        records.append(f"{dist_dir_name}/top_level.txt,,")

    if direct_url is not None:
        (dist_dir / "direct_url.json").write_text(direct_url, encoding="utf-8")
        records.append(f"{dist_dir_name}/direct_url.json,,")

    for rel_path, content in (files or {}).items():
        full_path = base_dir / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8")
        records.append(f"{rel_path},,")

    for extra_entry in record_entries or ():
        records.append(f"{extra_entry},,")

    if write_record:
        records.append(f"{dist_dir_name}/RECORD,,")
        (dist_dir / "RECORD").write_text("\n".join(records) + "\n", encoding="utf-8")

    return dist_dir


def _import_tracked(monkeypatch: pytest.MonkeyPatch, module_name: str):
    """Import ``module_name`` cleanly while guaranteeing teardown removal from ``sys.modules``."""
    before = set(sys.modules.keys())
    importlib.invalidate_caches()
    mod = importlib.import_module(module_name)
    added_items = {k: sys.modules[k] for k in (set(sys.modules.keys()) - before)}
    for k in added_items:
        sys.modules.pop(k, None)
    for k, v in added_items.items():
        monkeypatch.setitem(sys.modules, k, v)
    return mod


def _find_record(result: dict, name: str) -> Optional[dict]:
    """Return the first package record matching ``name`` (case-insensitive)."""
    target = pkgs.normalize_package_name(name)
    for rec in result.get("records", []):
        if pkgs.normalize_package_name(rec.get("name") or "") == target:
            return rec
    return None


# ---------------------------------------------------------------------------
# E-01 / V-01: Normalization, caching, deduplication, Python 3.8/3.9 fallback
# ---------------------------------------------------------------------------


def test_normalize_package_name_pep503():
    import pubrun._pep503 as pep503

    assert pep503.normalize_package_name is pkgs.normalize_package_name
    assert pep503._PEP503_RE is pkgs._PEP503_RE

    assert pep503.normalize_package_name("Scikit_Learn") == "scikit-learn"
    assert pep503.normalize_package_name("zope.interface") == "zope-interface"
    assert pep503.normalize_package_name("Foo__Bar--Baz..Qux") == "foo-bar-baz-qux"
    assert pep503.normalize_package_name("Pillow") == "pillow"

    assert pkgs.normalize_package_name("Scikit_Learn") == "scikit-learn"
    assert pkgs.normalize_package_name("zope.interface") == "zope-interface"
    assert pkgs.normalize_package_name("Foo__Bar--Baz..Qux") == "foo-bar-baz-qux"
    assert pkgs.normalize_package_name("Pillow") == "pillow"


def test_cache_single_scan_and_invalidation(tmp_path, monkeypatch):
    site_a = tmp_path / "site_a"
    site_b = tmp_path / "site_b"
    _write_dist(
        site_a,
        "synth-cache-one",
        "1.0.0",
        files={"synth_cache_one/__init__.py": "VALUE = 1\n"},
    )
    site_b.mkdir()
    monkeypatch.syspath_prepend(str(site_a))

    real_distributions = importlib.metadata.distributions
    call_count = 0

    def counting_distributions():
        nonlocal call_count
        call_count += 1
        return list(real_distributions())

    monkeypatch.setattr("importlib.metadata.distributions", counting_distributions)

    # First call scans once; repeated calls with unchanged environment reuse cache.
    idx1 = pkgs._get_distribution_index(use_cache=True)
    idx2 = pkgs._get_distribution_index(use_cache=True)
    versions = pkgs.get_installed_distribution_versions(use_cache=True)
    assert idx1 is idx2
    assert call_count == 1
    assert "synth-cache-one" in versions

    # Explicit invalidation triggers a fresh scan.
    pkgs.invalidate_package_cache()
    pkgs._get_distribution_index(use_cache=True)
    assert call_count == 2

    # Deterministic directory mtime bump via os.utime invalidates cache.
    st = os.stat(site_a)
    bumped_ns = st.st_mtime_ns + 5_000_000_000
    os.utime(site_a, ns=(st.st_atime_ns, bumped_ns))
    pkgs._get_distribution_index(use_cache=True)
    assert call_count == 3

    # Changing sys.path invalidates cache.
    monkeypatch.syspath_prepend(str(site_b))
    pkgs._get_distribution_index(use_cache=True)
    assert call_count == 4

    # Monkeypatching importlib.metadata.distributions invalidates cache.
    other_calls = 0

    def other_distributions():
        nonlocal other_calls
        other_calls += 1
        return list(real_distributions())

    monkeypatch.setattr("importlib.metadata.distributions", other_distributions)
    pkgs._get_distribution_index(use_cache=True)
    assert other_calls == 1


def test_dedup_duplicate_and_symlinked_sys_path(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_real"
    _write_dist(
        site_dir,
        "synth-dedup-pkg",
        "1.2.3",
        top_levels=["synth_dedup"],
        files={"synth_dedup/__init__.py": "X = 1\n"},
    )
    monkeypatch.syspath_prepend(str(site_dir))
    monkeypatch.syspath_prepend(str(site_dir))

    link_dir = tmp_path / "site_link"
    try:
        os.symlink(site_dir, link_dir)
    except (OSError, NotImplementedError):
        link_dir = None
    if link_dir is not None:
        monkeypatch.syspath_prepend(str(link_dir))

    _import_tracked(monkeypatch, "synth_dedup")

    idx = pkgs._get_distribution_index(use_cache=False)
    assert len(idx.module_to_dists["synth_dedup"]) == 1

    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    rec = _find_record(snap, "synth-dedup-pkg")
    assert rec is not None
    assert rec["version"] == "1.2.3"
    assert not any(u["module"] == "synth_dedup" for u in snap["unresolved"])


def test_fallback_python38_39_parity_and_record_filtering(tmp_path, monkeypatch):
    import importlib.machinery

    site_dir = tmp_path / "env" / "site_fallback"
    bin_file = tmp_path / "env" / "bin" / "synth-cli"
    bin_file.parent.mkdir(parents=True, exist_ok=True)
    bin_file.write_text("#!/bin/sh\n", encoding="utf-8")

    ext_suffix = importlib.machinery.EXTENSION_SUFFIXES[0]
    _write_dist(
        site_dir,
        "synth-inferred-pkg",
        "3.1.0",
        top_levels=None,
        files={
            "synth_inferred/__init__.py": "X = 1\n",
            "synth_single_mod.py": "Y = 2\n",
            "synth_hook.pth": "import os\n",
            f"synth_ext{ext_suffix}": "",
            "__pycache__/synth_single_mod.pyc": "",
        },
        record_entries=[
            "../bin/synth-cli",
        ],
    )
    monkeypatch.syspath_prepend(str(site_dir))

    # Parity check against importlib.metadata.packages_distributions on Python 3.10+.
    idx = pkgs._get_distribution_index(use_cache=False)
    assert "synth_inferred" in idx.module_to_dists
    assert "synth_single_mod" in idx.module_to_dists
    assert "synth_ext" in idx.module_to_dists
    assert ".." not in idx.module_to_dists
    assert "synth_hook.pth" not in idx.module_to_dists
    assert "__pycache__" not in idx.module_to_dists

    if sys.version_info >= (3, 11) and hasattr(importlib.metadata, "packages_distributions"):
        stdlib_map = importlib.metadata.packages_distributions()
        expected_stdlib_mods = ("synth_inferred", "synth_single_mod")
        if sys.version_info >= (3, 12):
            expected_stdlib_mods += ("synth_ext",)
        for mod_name in expected_stdlib_mods:
            assert "synth-inferred-pkg" in stdlib_map.get(mod_name, [])

    # Verify resolution still succeeds when packages_distributions does not exist (Python 3.8/3.9).
    monkeypatch.delattr(importlib.metadata, "packages_distributions", raising=False)
    pkgs.invalidate_package_cache()
    _import_tracked(monkeypatch, "synth_inferred")
    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    rec = _find_record(snap, "synth-inferred-pkg")
    assert rec is not None
    assert rec["name"] == "synth-inferred-pkg"
    assert rec["version"] == "3.1.0"
    assert rec["import_names"] == ["synth_inferred"]


def test_installed_distribution_versions_helper(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_versions"
    _write_dist(
        site_dir,
        "Synth_Helper_Pkg",
        "4.5.6",
        files={"synth_helper_pkg/__init__.py": "A = 1\n"},
        direct_url=json.dumps({"dir_info": {"editable": True}, "url": "file:///tmp/unused"}),
    )
    monkeypatch.syspath_prepend(str(site_dir))

    versions = pkgs.get_installed_distribution_versions(use_cache=True)
    assert "synth-helper-pkg" in versions
    entry = versions["synth-helper-pkg"]
    assert entry["name"] == "Synth_Helper_Pkg"
    assert entry["version"] == "4.5.6"
    assert entry["editable"] is True
    assert isinstance(entry["location"], str)
    assert "synth_helper_pkg" not in sys.modules


# ---------------------------------------------------------------------------
# E-02 / V-02: Resolution edge cases, concurrency, proxies, no-import invariant
# ---------------------------------------------------------------------------


def test_import_name_mismatch_resolves_canonical_distribution(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_mismatch"
    _write_dist(
        site_dir,
        "synth-scikit-learn",
        "2.3.4",
        top_levels=["synth_skl"],
        files={"synth_skl/__init__.py": "MODEL = 'rf'\n"},
    )
    monkeypatch.syspath_prepend(str(site_dir))
    _import_tracked(monkeypatch, "synth_skl")

    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    rec = _find_record(snap, "synth-scikit-learn")
    assert rec is not None
    assert rec["name"] == "synth-scikit-learn"
    assert rec["version"] == "2.3.4"
    assert rec["editable"] is False
    assert isinstance(rec["location"], str) and str(site_dir) in rec["location"]
    assert rec["source"] == "imported"
    assert rec["import_names"] == ["synth_skl"]


def test_namespace_package_resolves_only_loaded_submodule_distribution(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_ns"
    _write_dist(
        site_dir,
        "synth-ns-a",
        "1.0.0",
        top_levels=["synth_ns"],
        files={"synth_ns/part_a/__init__.py": "PART = 'a'\n"},
    )
    _write_dist(
        site_dir,
        "synth-ns-b",
        "2.0.0",
        top_levels=["synth_ns"],
        files={"synth_ns/part_b/__init__.py": "PART = 'b'\n"},
    )
    monkeypatch.syspath_prepend(str(site_dir))
    _import_tracked(monkeypatch, "synth_ns.part_a")

    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    rec_a = _find_record(snap, "synth-ns-a")
    rec_b = _find_record(snap, "synth-ns-b")

    assert rec_a is not None
    assert rec_a["version"] == "1.0.0"
    assert rec_a["import_names"] == ["synth_ns.part_a"]
    assert rec_b is None
    assert not any(u["module"].startswith("synth_ns") for u in snap["unresolved"])


def test_ambiguous_mapping_and_bare_namespace_mark_partial(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_ambig"
    # Case 1: Two distributions claim the same top-level module with no RECORD paths.
    _write_dist(
        site_dir,
        "synth-ambig-one",
        "1.0.0",
        top_levels=["synth_ambig_mod"],
        files={"synth_ambig_mod.py": "VAL = 1\n"},
        write_record=False,
    )
    _write_dist(
        site_dir,
        "synth-ambig-two",
        "2.0.0",
        top_levels=["synth_ambig_mod"],
        write_record=False,
    )
    # Case 2: Bare namespace package imported without any loaded submodule.
    _write_dist(
        site_dir,
        "synth-bare-ns-a",
        "1.0.0",
        top_levels=["synth_bare_ns"],
        files={"synth_bare_ns/sub_a.py": "A = 1\n"},
    )
    _write_dist(
        site_dir,
        "synth-bare-ns-b",
        "1.0.0",
        top_levels=["synth_bare_ns"],
        files={"synth_bare_ns/sub_b.py": "B = 2\n"},
    )
    monkeypatch.syspath_prepend(str(site_dir))
    _import_tracked(monkeypatch, "synth_ambig_mod")
    _import_tracked(monkeypatch, "synth_bare_ns")

    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    assert snap["capture_state"]["status"] == "partial"
    assert snap["capture_state"].get("warnings")

    unresolved_by_mod = {u["module"]: u for u in snap["unresolved"]}
    assert "synth_ambig_mod" in unresolved_by_mod
    assert unresolved_by_mod["synth_ambig_mod"]["reason"] == "ambiguous"
    assert unresolved_by_mod["synth_ambig_mod"]["candidates"] == [
        "synth-ambig-one",
        "synth-ambig-two",
    ]

    assert "synth_bare_ns" in unresolved_by_mod
    assert unresolved_by_mod["synth_bare_ns"]["reason"] == "ambiguous"
    assert unresolved_by_mod["synth_bare_ns"]["candidates"] == [
        "synth-bare-ns-a",
        "synth-bare-ns-b",
    ]
    assert _find_record(snap, "synth-ambig-one") is None
    assert _find_record(snap, "synth-bare-ns-a") is None


def test_stdlib_and_builtin_modules_excluded_cleanly(tmp_path, monkeypatch):
    import json as _json_mod  # noqa: F401
    import math as _math_mod  # noqa: F401

    stdlib_dir = Path(sysconfig.get_paths()["stdlib"])
    fake_stdlib_mod = types.ModuleType("_synth_generated_stdlib")
    fake_stdlib_mod.__file__ = str(stdlib_dir / "_synth_generated_stdlib.py")
    monkeypatch.setitem(sys.modules, "_synth_generated_stdlib", fake_stdlib_mod)

    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    record_names = {r["name"].lower() for r in snap["records"]}
    unresolved_mods = {u["module"] for u in snap["unresolved"]}
    local_mods = set(snap["local_modules"])

    for std_name in ("json", "sys", "math", "_synth_generated_stdlib"):
        assert std_name not in record_names
        assert std_name not in unresolved_mods
        assert std_name not in local_mods
    assert snap["capture_state"]["status"] == "complete"


def test_local_only_module_classified_without_partial(tmp_path, monkeypatch):
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    (work_dir / "synth_local_helper.py").write_text("HELPER = True\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(work_dir))
    _import_tracked(monkeypatch, "synth_local_helper")

    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    assert "synth_local_helper" in snap["local_modules"]
    assert _find_record(snap, "synth_local_helper") is None
    assert not any(u["module"] == "synth_local_helper" for u in snap["unresolved"])
    assert snap["capture_state"]["status"] == "complete"


def test_unmapped_site_package_module_marks_partial(tmp_path, monkeypatch):
    sp_dir = tmp_path / "site-packages"
    sp_dir.mkdir()
    (sp_dir / "synth_orphan_lib.py").write_text("ORPHAN = 1\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(sp_dir))
    _import_tracked(monkeypatch, "synth_orphan_lib")

    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    assert snap["capture_state"]["status"] == "partial"
    matches = [u for u in snap["unresolved"] if u["module"] == "synth_orphan_lib"]
    assert len(matches) == 1
    assert matches[0]["reason"] == "unmapped_site_package"
    assert "synth_orphan_lib" not in snap["local_modules"]
    assert _find_record(snap, "synth_orphan_lib") is None


def test_editable_direct_url_variants_and_no_url_leak(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_editable"
    secret_url = "https://alice:top_secret_token_987@private.example.invalid/org/repo.git"

    _write_dist(
        site_dir,
        "synth-edit-true",
        "1.0.0",
        top_levels=["synth_edit_true"],
        files={"synth_edit_true/__init__.py": "E = 1\n"},
        direct_url=json.dumps({"dir_info": {"editable": True}, "url": secret_url}),
    )
    _write_dist(
        site_dir,
        "synth-edit-false",
        "1.0.0",
        top_levels=["synth_edit_false"],
        files={"synth_edit_false/__init__.py": "E = 2\n"},
        direct_url=json.dumps({"dir_info": {"editable": False}, "url": secret_url}),
    )
    _write_dist(
        site_dir,
        "synth-edit-omitted",
        "1.0.0",
        top_levels=["synth_edit_omitted"],
        files={"synth_edit_omitted/__init__.py": "E = 3\n"},
        direct_url=json.dumps({"dir_info": {}, "url": secret_url}),
    )
    _write_dist(
        site_dir,
        "synth-edit-nondict",
        "1.0.0",
        top_levels=["synth_edit_nondict"],
        files={"synth_edit_nondict/__init__.py": "E = 4\n"},
        direct_url="[]",
    )
    _write_dist(
        site_dir,
        "synth-edit-nonjson",
        "1.0.0",
        top_levels=["synth_edit_nonjson"],
        files={"synth_edit_nonjson/__init__.py": "E = 5\n"},
        direct_url=f"not-json dir_info {secret_url}",
    )

    monkeypatch.syspath_prepend(str(site_dir))
    for mod in (
        "synth_edit_true",
        "synth_edit_false",
        "synth_edit_omitted",
        "synth_edit_nondict",
        "synth_edit_nonjson",
    ):
        _import_tracked(monkeypatch, mod)

    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    assert _find_record(snap, "synth-edit-true")["editable"] is True
    assert _find_record(snap, "synth-edit-false")["editable"] is False
    assert _find_record(snap, "synth-edit-omitted")["editable"] is False
    assert _find_record(snap, "synth-edit-nondict")["editable"] is False
    assert _find_record(snap, "synth-edit-nonjson")["editable"] is True

    serialized = json.dumps(snap)
    assert "top_secret_token_987" not in serialized
    assert "private.example.invalid" not in serialized


def test_editable_pep660_setuptools_finder_resolves_outside_site_packages(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_pep660"
    src_dir = tmp_path / "repo_src"
    pkg_dir = src_dir / "synth_pep660_pkg"
    pkg_dir.mkdir(parents=True)
    (pkg_dir / "__init__.py").write_text("PEP660 = True\n", encoding="utf-8")

    # Setuptools PEP 660 editable installs omit top_level.txt and package files
    # from RECORD, recording only the __editable__ finder shim and direct_url.json.
    _write_dist(
        site_dir,
        "synth-pep660-pkg",
        "1.2.0",
        top_levels=None,
        files={"__editable___synth_pep660_pkg_1_2_0_finder.py": "# finder shim\n"},
        direct_url=json.dumps({"dir_info": {"editable": True}, "url": f"file://{src_dir}"}),
    )
    monkeypatch.syspath_prepend(str(site_dir))
    monkeypatch.syspath_prepend(str(src_dir))
    _import_tracked(monkeypatch, "synth_pep660_pkg")

    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    rec = _find_record(snap, "synth-pep660-pkg")
    assert rec is not None
    assert rec["name"] == "synth-pep660-pkg"
    assert rec["version"] == "1.2.0"
    assert rec["editable"] is True
    assert rec["import_names"] == ["synth_pep660_pkg"]
    assert "synth_pep660_pkg" not in snap["local_modules"]


def test_missing_metadata_and_corrupt_dist_degrade_to_partial(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_missing_meta"
    _write_dist(
        site_dir,
        "synth-noname-pkg",
        "1.0.0",
        top_levels=["synth_noname_mod"],
        files={"synth_noname_mod/__init__.py": "X = 1\n"},
        include_name_header=False,
    )
    monkeypatch.syspath_prepend(str(site_dir))
    _import_tracked(monkeypatch, "synth_noname_mod")

    # Imported-only mode: flags missing_metadata without emitting a None-named record.
    snap_imp = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    assert snap_imp["capture_state"]["status"] == "partial"
    assert all(isinstance(r.get("name"), str) and r["name"] for r in snap_imp["records"])
    assert any(
        u["module"] == "synth_noname_mod" and u["reason"] == "missing_metadata"
        for u in snap_imp["unresolved"]
    )

    # Full-environment mode: omits broken record and reports partial.
    snap_full = pkgs.resolve_packages_snapshot(
        {"capture": {"packages": {"mode": "full-environment"}}}
    )
    assert snap_full["capture_state"]["status"] == "partial"
    assert all(isinstance(r.get("name"), str) and r["name"] for r in snap_full["records"])
    assert any(u["reason"] == "missing_metadata" for u in snap_full["unresolved"])

    # Distribution whose metadata property raises must also degrade cleanly.
    class BrokenDist:
        _path = tmp_path / "broken-0.1.dist-info"

        @property
        def metadata(self):
            raise RuntimeError("corrupt metadata stream")

    monkeypatch.setattr("importlib.metadata.distributions", lambda: [BrokenDist()])
    snap_err = pkgs.resolve_packages_snapshot(
        {"capture": {"packages": {"mode": "full-environment"}}}
    )
    assert snap_err["records"] == []
    assert snap_err["capture_state"]["status"] == "partial"
    assert snap_err["unresolved"][0]["reason"] == "metadata_error"


def test_concurrent_sys_modules_mutation_and_lazy_proxy_safety(monkeypatch):
    import time

    class ExplodingProxy:
        def __getattr__(self, name):
            raise RuntimeError(f"lazy proxy failed on {name}")

    monkeypatch.setitem(sys.modules, "synth_lazy_proxy", ExplodingProxy())

    # Warm index once so concurrent stress exercises snapshotting and resolution
    # rather than stalling cold metadata reads behind GIL contention.
    pkgs._get_distribution_index(use_cache=True)

    stop_event = threading.Event()
    mutator_errors: List[Exception] = []
    mutations = 0

    def mutator():
        nonlocal mutations
        idx = 0
        try:
            while not stop_event.is_set():
                key = f"_synth_concurrent_mod_{idx % 40}"
                sys.modules[key] = types.ModuleType(key)
                if idx >= 10:
                    sys.modules.pop(f"_synth_concurrent_mod_{(idx - 10) % 40}", None)
                idx += 1
                mutations += 1
                if idx % 20 == 0:
                    time.sleep(0.0001)
        except Exception as exc:
            mutator_errors.append(exc)
        finally:
            for i in range(40):
                sys.modules.pop(f"_synth_concurrent_mod_{i}", None)

    worker = threading.Thread(target=mutator, daemon=True)
    worker.start()
    try:
        for _ in range(25):
            result = pkgs.get_packages({"capture": {"packages": {"mode": "imported-only"}}})
            assert result["mode"] == "imported-only"
            assert isinstance(result["records"], list)
    finally:
        stop_event.set()
        worker.join(timeout=5)

    assert not mutator_errors
    assert mutations > 0
    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    assert "synth_lazy_proxy" in snap["local_modules"]

    # Also verify _snapshot_sys_modules retries cleanly when sys.modules raises RuntimeError.
    class FlakyModules(dict):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.copy_calls = 0

        def copy(self):
            self.copy_calls += 1
            if self.copy_calls < 3:
                raise RuntimeError("dictionary changed size during iteration")
            return super().copy()

    flaky = FlakyModules({"json": sys.modules["json"]})
    monkeypatch.setattr(pkgs.sys, "modules", flaky)
    snap_items = pkgs._snapshot_sys_modules()
    assert flaky.copy_calls == 3
    assert any(k == "json" for k, _ in snap_items)


def test_no_import_invariant_never_executes_unloaded_module(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_no_import"
    sentinel = tmp_path / "must_not_exist.sentinel"
    payload = (
        f"from pathlib import Path\n"
        f"Path({str(sentinel)!r}).write_text('imported', encoding='utf-8')\n"
        f"raise AssertionError('must not be imported')\n"
    )
    _write_dist(
        site_dir,
        "synth-never-import",
        "1.0.0",
        top_levels=["synth_never_import"],
        files={"synth_never_import/__init__.py": payload},
    )
    monkeypatch.syspath_prepend(str(site_dir))

    for mode in ("off", "imported-only", "imported-transitive", "top-level-installed", "full-environment"):
        pkgs.get_packages({"capture": {"packages": {"mode": mode}}})

    versions = pkgs.get_installed_distribution_versions(use_cache=True)
    assert "synth-never-import" in versions
    assert not sentinel.exists()
    assert "synth_never_import" not in sys.modules


# ---------------------------------------------------------------------------
# E-03 / V-03: top-level-installed mode and manifest schema conformance
# ---------------------------------------------------------------------------


def test_top_level_installed_filters_dependencies_and_ignores_self_and_extras(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_top_level"
    _write_dist(
        site_dir,
        "synth-root-pkg",
        "1.0.0",
        requires=[
            "synth-dep-pkg>=1.0",
            "synth_root_pkg[all]",
            'synth-extra-only>=1.0; extra == "dev"',
        ],
        files={"synth_root_pkg/__init__.py": "R = 1\n"},
    )
    _write_dist(
        site_dir,
        "synth-dep-pkg",
        "1.0.0",
        files={"synth_dep_pkg/__init__.py": "D = 1\n"},
    )
    _write_dist(
        site_dir,
        "synth-extra-only",
        "1.0.0",
        files={"synth_extra_only/__init__.py": "E = 1\n"},
    )

    monkeypatch.syspath_prepend(str(site_dir))

    top_res = pkgs.get_packages({"capture": {"packages": {"mode": "top-level-installed"}}})
    full_res = pkgs.get_packages({"capture": {"packages": {"mode": "full-environment"}}})

    assert top_res["mode"] == "top-level-installed"
    assert _find_record(top_res, "synth-root-pkg") is not None
    assert _find_record(top_res, "synth-extra-only") is not None
    assert _find_record(top_res, "synth-dep-pkg") is None

    assert _find_record(full_res, "synth-root-pkg") is not None
    assert _find_record(full_res, "synth-extra-only") is not None
    assert _find_record(full_res, "synth-dep-pkg") is not None


def test_get_packages_schema_conformance_and_default_mode(tmp_path, monkeypatch):
    schema_path = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    defs = schema["$defs"]
    pkg_subschema = dict(defs["packages_section"])
    pkg_subschema["$defs"] = defs

    allowed_section_keys = set(defs["packages_section"]["properties"].keys())
    allowed_record_keys = set(defs["package_record"]["properties"].keys())
    allowed_state_keys = set(defs["capture_state"]["properties"].keys())

    site_dir = tmp_path / "site_schema"
    _write_dist(
        site_dir,
        "synth-schema-good",
        "1.0.0",
        top_levels=["synth_schema_mod"],
        files={"synth_schema_mod/__init__.py": "OK = 1\n"},
    )
    _write_dist(
        site_dir,
        "synth-schema-broken",
        "1.0.0",
        top_levels=["synth_schema_broken"],
        files={"synth_schema_broken/__init__.py": "BAD = 1\n"},
        include_name_header=False,
    )
    monkeypatch.syspath_prepend(str(site_dir))
    _import_tracked(monkeypatch, "synth_schema_mod")
    _import_tracked(monkeypatch, "synth_schema_broken")

    # Default config keeps mode="imported-only".
    default_res = pkgs.get_packages({})
    assert default_res["mode"] == "imported-only"

    # mode="off" suppresses cleanly without emitting "mode".
    off_res = pkgs.get_packages({"capture": {"packages": {"mode": "off"}}})
    assert off_res == {"capture_state": {"status": "suppressed"}}

    try:
        import jsonschema
    except ImportError:
        jsonschema = None

    for cfg in (
        {},
        {"capture": {"packages": {"mode": "off"}}},
        {"capture": {"packages": {"mode": "imported-only"}}},
        {"capture": {"packages": {"mode": "imported-transitive"}}},
        {"capture": {"packages": {"mode": "top-level-installed"}}},
        {"capture": {"packages": {"mode": "full-environment"}}},
    ):
        result = pkgs.get_packages(cfg)
        assert set(result.keys()).issubset(allowed_section_keys)
        state = result["capture_state"]
        assert set(state.keys()).issubset(allowed_state_keys)
        if "detail" in state:
            assert isinstance(state["detail"], str) and state["detail"]
        for rec in result.get("records", []):
            assert set(rec.keys()).issubset(allowed_record_keys)
            assert isinstance(rec["name"], str) and rec["name"]
        if jsonschema is not None:
            jsonschema.validate(result, pkg_subschema)


# ---------------------------------------------------------------------------
# E-02 / E-05: Single METADATA read, lazy direct_url/requires/_markers, RECORD fast path
# ---------------------------------------------------------------------------


def test_distribution_index_reads_metadata_once_and_defers_direct_url_and_requires(
    tmp_path, monkeypatch
):
    site_dir = tmp_path / "site_counts"
    for idx in range(8):
        reqs = [f"synth-io-pkg-{(idx + 1) % 8}>=1.0"] if idx % 2 == 0 else None
        _write_dist(
            site_dir,
            f"synth-io-pkg-{idx}",
            f"1.0.{idx}",
            top_levels=[f"synth_io_mod_{idx}"],
            files={f"synth_io_mod_{idx}/__init__.py": f"VAL = {idx}\n"},
            requires=reqs,
            direct_url=json.dumps({"dir_info": {"editable": idx == 0}, "url": "file:///unused"}),
        )

    monkeypatch.syspath_prepend(str(site_dir))
    _import_tracked(monkeypatch, "synth_io_mod_0")

    metadata_reads: Dict[str, int] = {}
    requires_txt_reads: Dict[str, int] = {}
    direct_url_reads: Dict[str, int] = {}

    class _CountingPathDistribution(importlib.metadata.PathDistribution):
        @property
        def metadata(self):
            key = self._path.name
            metadata_reads[key] = metadata_reads.get(key, 0) + 1
            return super().metadata

        def read_text(self, filename):
            key = self._path.name
            if filename == "requires.txt":
                requires_txt_reads[key] = requires_txt_reads.get(key, 0) + 1
            elif filename == "direct_url.json":
                direct_url_reads[key] = direct_url_reads.get(key, 0) + 1
            return super().read_text(filename)

    counting_dists = [
        _CountingPathDistribution(p)
        for p in sorted(site_dir.glob("*.dist-info"))
    ]
    assert len(counting_dists) == 8

    monkeypatch.setattr("importlib.metadata.distributions", lambda: list(counting_dists))
    pkgs.invalidate_package_cache()

    # Building the index reads METADATA at most once per distribution and reads
    # zero requires.txt or direct_url.json files.
    index = pkgs._get_distribution_index(use_cache=True)
    assert len(index.by_normalized_name) == 8
    assert all(count == 1 for count in metadata_reads.values())
    assert sum(metadata_reads.values()) == 8
    assert requires_txt_reads == {}
    assert direct_url_reads == {}

    # imported-only mode reads direct_url.json ONLY for the 1 imported distribution.
    snap = pkgs.resolve_packages_snapshot({"capture": {"packages": {"mode": "imported-only"}}})
    rec0 = _find_record(snap, "synth-io-pkg-0")
    assert rec0 is not None
    assert rec0["version"] == "1.0.0"
    assert rec0["editable"] is True
    assert list(direct_url_reads.keys()) == ["synth_io_pkg_0-1.0.0.dist-info"]
    assert direct_url_reads["synth_io_pkg_0-1.0.0.dist-info"] == 1
    assert requires_txt_reads == {}
    assert sum(metadata_reads.values()) == 8

    # Accessing info.requires on all .dist-info dists (e.g. top-level-installed)
    # still performs zero requires.txt probes and zero extra METADATA reads.
    top_snap = pkgs.resolve_packages_snapshot(
        {"capture": {"packages": {"mode": "top-level-installed"}}}
    )
    assert top_snap["mode"] == "top-level-installed"
    assert requires_txt_reads == {}
    assert sum(metadata_reads.values()) == 8


def test_legacy_egg_info_and_dict_mock_lazy_requires(tmp_path, monkeypatch):
    requires_accessed = 0

    class _LegacyMockDist:
        _path = tmp_path / "legacy_pkg-1.0.0.egg-info"
        version = "1.0.0"

        @property
        def metadata(self):
            return {"Name": "legacy-pkg"}

        @property
        def requires(self):
            nonlocal requires_accessed
            requires_accessed += 1
            return ["legacy-dep>=1.0"]

        def locate_file(self, rel):
            return tmp_path / str(rel)

        def read_text(self, filename):
            if filename == "top_level.txt":
                return "legacy_pkg\n"
            return None

    class _DepMockDist:
        _path = tmp_path / "legacy_dep-2.0.0.egg-info"
        version = "2.0.0"

        @property
        def metadata(self):
            return {"Name": "legacy-dep"}

        @property
        def requires(self):
            return []

        def locate_file(self, rel):
            return tmp_path / str(rel)

        def read_text(self, filename):
            if filename == "top_level.txt":
                return "legacy_dep\n"
            return None

    monkeypatch.setattr(
        "importlib.metadata.distributions",
        lambda: [_LegacyMockDist(), _DepMockDist()],
    )
    pkgs.invalidate_package_cache()

    # Indexing does not touch .requires eagerly.
    idx = pkgs._get_distribution_index(use_cache=True)
    assert requires_accessed == 0
    assert idx.by_normalized_name["legacy-pkg"].version == "1.0.0"

    # top-level-installed resolves .requires lazily and caches it.
    snap = pkgs.resolve_packages_snapshot(
        {"capture": {"packages": {"mode": "top-level-installed"}}}
    )
    assert requires_accessed == 1
    assert _find_record(snap, "legacy-pkg") is not None
    assert _find_record(snap, "legacy-dep") is None
    # Subsequent access reuses cached tuple on _DistInfo.
    assert idx.by_normalized_name["legacy-pkg"].requires == ("legacy-dep>=1.0",)
    assert requires_accessed == 1


def test_imported_only_and_full_env_leave_markers_unloaded(tmp_path):
    import subprocess

    site_dir = tmp_path / "site_markers"
    _write_dist(
        site_dir,
        "synth-markers-pkg",
        "1.0.0",
        top_levels=["synth_markers_mod"],
        files={"synth_markers_mod/__init__.py": "M = 1\n"},
    )
    src_dir = Path(__file__).resolve().parents[1] / "src"
    code = (
        "import json, sys\n"
        f"sys.path.insert(0, {str(src_dir)!r})\n"
        f"sys.path.insert(0, {str(site_dir)!r})\n"
        "import synth_markers_mod\n"
        "import pubrun.capture.packages as pkgs\n"
        "for mode in ('off', 'imported-only', 'full-environment'):\n"
        "    pkgs.resolve_packages_snapshot({'capture': {'packages': {'mode': mode}}})\n"
        "before_trans = 'pubrun.capture._markers' in sys.modules\n"
        "pkgs.resolve_packages_snapshot({'capture': {'packages': {'mode': 'imported-transitive'}}})\n"
        "after_trans = 'pubrun.capture._markers' in sys.modules\n"
        "print(json.dumps({'before_trans': before_trans, 'after_trans': after_trans}))\n"
    )
    res = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert res.returncode == 0, f"stderr: {res.stderr}"
    data = json.loads(res.stdout.strip())
    assert data["before_trans"] is False
    assert data["after_trans"] is True


def test_symlinked_dist_info_directory_deduplicates(tmp_path, monkeypatch):
    site_a = tmp_path / "site_a"
    site_b = tmp_path / "site_b"
    site_b.mkdir()
    dist_dir = _write_dist(
        site_a,
        "synth-symdist-pkg",
        "1.0.0",
        top_levels=["synth_symdist"],
        files={"synth_symdist/__init__.py": "S = 1\n"},
    )
    sym_dist = site_b / dist_dir.name
    try:
        os.symlink(dist_dir, sym_dist)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not supported in this environment")

    monkeypatch.syspath_prepend(str(site_a))
    monkeypatch.syspath_prepend(str(site_b))
    pkgs.invalidate_package_cache()

    idx = pkgs._get_distribution_index(use_cache=False)
    assert len(idx.module_to_dists["synth_symdist"]) == 1


def test_fast_path_record_parsing_matches_csv_pureposixpath():
    import csv
    import inspect
    from pathlib import PurePosixPath

    raw_record = "\n".join(
        [
            "",
            ",sha256=empty,0",
            "pkg_alpha/__init__.py,sha256=abc,10",
            "pkg_alpha/sub/mod.py,sha256=def,20",
            "pkg_alpha-1.0.0.dist-info/METADATA,sha256=meta,30",
            "../bin/cli-tool,sha256=bin,40",
            "__pycache__/single_mod.cpython-312.pyc,sha256=pyc,50",
            '"comma,pkg/mod.py",sha256=q1,60',
            '"comma,single.py",sha256=q2,70',
            "./rel_pkg/mod.py,sha256=rel,80",
            "/abs_pkg/mod.py,sha256=abs,90",
            "trailing_dir/,,",
            "dot_end_pkg/.,sha256=dot,100",
            "nested_dot/sub/.,sha256=ndot,110",
            "single_root_mod.py,sha256=single,120",
            "single_root_ext.pth,sha256=pth,130",
        ]
    )

    class _RecordOnlyDist:
        def read_text(self, filename):
            if filename == "RECORD":
                return raw_record
            return None

    # Reference algorithm (csv.reader + PurePosixPath)
    ref_inferred: List[str] = []
    ref_seen = set()
    for row in csv.reader(raw_record.splitlines()):
        if not row or not row[0]:
            continue
        entry = row[0]
        parts = PurePosixPath(entry).parts
        if parts and len(parts) > 1:
            candidate = parts[0]
        else:
            candidate = inspect.getmodulename(entry) or entry
        if candidate and "." not in candidate and candidate != "__pycache__":
            if candidate not in ref_seen:
                ref_seen.add(candidate)
                ref_inferred.append(candidate)

    got = pkgs._extract_top_levels(_RecordOnlyDist())
    assert got == tuple(ref_inferred)
    assert "pkg_alpha" in got
    assert "comma,pkg" in got
    assert "comma,single" in got
    assert "rel_pkg" in got
    assert "nested_dot" in got
    assert "single_root_mod" in got
    assert "dot_end_pkg" not in got
    assert ".." not in got
    assert "__pycache__" not in got


# ---------------------------------------------------------------------------
# E-01 (PERF-01): Header-only METADATA parsing and lazy top_levels
# ---------------------------------------------------------------------------


def _reference_dist_summary(dist: importlib.metadata.Distribution):
    """Extract reference (name, version, requires, top_levels) using stdlib dist.metadata."""
    meta = dist.metadata
    raw_name = pkgs._read_metadata_name(meta)
    name = raw_name.strip() if raw_name and raw_name.strip() else None
    version = pkgs._read_metadata_version(meta)
    raw_reqs = meta.get_all("Requires-Dist") if hasattr(meta, "get_all") else None
    requires = tuple(r for r in raw_reqs if isinstance(r, str)) if raw_reqs else ()
    top_levels = pkgs._extract_top_levels(dist)
    return name, version, requires, top_levels


def test_header_only_metadata_parity_long_readme_folded_crlf_and_malformed_header(
    tmp_path, monkeypatch
):
    site_dir = tmp_path / "site_header_parity"

    # 1. Long README body after headers (including fake header-looking lines in body)
    d_readme = _write_dist(
        site_dir,
        "synth-readme-pkg",
        "2.1.0",
        top_levels=["synth_readme"],
        files={"synth_readme/__init__.py": "X = 1\n"},
    )
    body = ("Name: wrong-body-name\nRequires-Dist: fake-body-dep\n" + ("lorem ipsum " * 80) + "\n") * 200
    (d_readme / "METADATA").write_text(
        "Metadata-Version: 2.1\n"
        "Name: synth-readme-pkg\n"
        "Version: 2.1.0\n"
        "Requires-Dist: dep-alpha>=1.0\n"
        "\n"
        + body,
        encoding="utf-8",
    )

    # 2. Folded Requires-Dist continuation line
    d_folded = _write_dist(
        site_dir,
        "synth-folded-pkg",
        "1.4.0",
        top_levels=["synth_folded"],
        files={"synth_folded/__init__.py": "X = 2\n"},
    )
    (d_folded / "METADATA").write_text(
        "Metadata-Version: 2.1\n"
        "Name: synth-folded-pkg\n"
        "Version: 1.4.0\n"
        "Requires-Dist: dep-folded>=2.0;\n"
        " python_version >= '3.8'\n"
        "\n"
        "Long description body.\n",
        encoding="utf-8",
    )

    # 3. CRLF line endings
    d_crlf = _write_dist(
        site_dir,
        "synth-crlf-pkg",
        "3.0.1",
        top_levels=["synth_crlf"],
        files={"synth_crlf/__init__.py": "X = 3\n"},
    )
    (d_crlf / "METADATA").write_bytes(
        b"Metadata-Version: 2.1\r\n"
        b"Name: synth-crlf-pkg\r\n"
        b"Version: 3.0.1\r\n"
        b"Requires-Dist: dep-crlf>=0.5\r\n"
        b"\r\n"
        b"CRLF README body\r\n\r\nMore text\r\n"
    )

    # 4. Header line without a colon before the blank line
    d_nocolon = _write_dist(
        site_dir,
        "synth-nocolon-pkg",
        "0.9.0",
        top_levels=["synth_nocolon"],
        files={"synth_nocolon/__init__.py": "X = 4\n"},
    )
    (d_nocolon / "METADATA").write_text(
        "Metadata-Version: 2.1\n"
        "Name: synth-nocolon-pkg\n"
        "Version: 0.9.0\n"
        "this line has no colon\n"
        "Requires-Dist: dep-after-nocolon>=1.0\n"
        "\n"
        "Body text\n",
        encoding="utf-8",
    )

    dists = [
        importlib.metadata.PathDistribution(p)
        for p in (d_readme, d_folded, d_crlf, d_nocolon)
    ]
    expected = {
        pkgs.normalize_package_name(ref[0]): ref
        for ref in (_reference_dist_summary(d) for d in dists)
        if ref[0] is not None
    }

    monkeypatch.setattr("importlib.metadata.distributions", lambda: list(dists))
    idx = pkgs._get_distribution_index(use_cache=False)

    assert set(idx.by_normalized_name.keys()) == set(expected.keys())
    for norm_name, (exp_name, exp_ver, exp_reqs, exp_tops) in expected.items():
        info = idx.by_normalized_name[norm_name]
        assert (info.name, info.version, info.requires, info.top_levels) == (
            exp_name,
            exp_ver,
            exp_reqs,
            exp_tops,
        )


def test_header_only_leading_blank_line_does_not_fall_through_to_pkg_info(
    tmp_path, monkeypatch
):
    site_dir = tmp_path / "site_leading_blank"
    dist_dir = _write_dist(
        site_dir,
        "synth-leading-blank",
        "1.0.0",
        top_levels=["synth_leading_blank"],
        files={"synth_leading_blank/__init__.py": "X = 1\n"},
    )
    (dist_dir / "METADATA").write_text(
        "\n\nName: synth-leading-blank\nVersion: 1.0.0\n",
        encoding="utf-8",
    )
    # Sibling PKG-INFO with a valid Name must NOT be read when METADATA starts with \n\n.
    (dist_dir / "PKG-INFO").write_text(
        "Metadata-Version: 2.1\nName: wrong-pkg-info-fallback\nVersion: 9.9.9\n",
        encoding="utf-8",
    )

    path_dist = importlib.metadata.PathDistribution(dist_dir)
    # Stdlib metadata treats the leading blank line as empty headers -> Name is None.
    assert pkgs._read_metadata_name(path_dist.metadata) is None

    monkeypatch.setattr("importlib.metadata.distributions", lambda: [path_dist])
    idx = pkgs._get_distribution_index(use_cache=False)

    assert idx.by_normalized_name == {}
    assert len(idx.metadata_errors) == 1
    assert idx.metadata_errors[0]["reason"] == "missing_metadata"
    assert "synth-leading-blank" in idx.error_by_dist_name
    assert "synth_leading_blank" in idx.error_by_module


def test_header_only_missing_name_and_metadata_override_and_shadowed_dists(
    tmp_path, monkeypatch
):
    site_a = tmp_path / "site_a"
    site_b = tmp_path / "site_b"

    # Missing Name header
    d_missing = _write_dist(
        site_a,
        "synth-missing-name",
        "1.0.0",
        top_levels=["synth_missing_mod"],
        files={"synth_missing_mod/__init__.py": "X = 1\n"},
        include_name_header=False,
    )

    # Distribution whose class overrides metadata property
    d_override_dir = _write_dist(
        site_a,
        "synth-override-pkg",
        "2.0.0",
        top_levels=["synth_override_mod"],
        files={"synth_override_mod/__init__.py": "X = 2\n"},
        requires=["override-dep>=1.0"],
    )
    override_calls = 0

    class _OverrideMetadataDist(importlib.metadata.PathDistribution):
        @property
        def metadata(self):
            nonlocal override_calls
            override_calls += 1
            return super().metadata

    # Two shadowed distributions sharing the same normalized name across two site dirs
    d_shadow_a = _write_dist(
        site_a,
        "Synth_Shadow",
        "1.0.0",
        top_levels=["shadow_shared", "shadow_only_a"],
        files={
            "shadow_shared/__init__.py": "V = 1\n",
            "shadow_only_a/__init__.py": "A = 1\n",
        },
        requires=["dep-a>=1.0"],
    )
    d_shadow_b = _write_dist(
        site_b,
        "synth-shadow",
        "2.0.0",
        top_levels=["shadow_shared", "shadow_only_b"],
        files={
            "shadow_shared/__init__.py": "V = 2\n",
            "shadow_only_b/__init__.py": "B = 2\n",
        },
        requires=["dep-b>=2.0"],
    )

    dists = [
        importlib.metadata.PathDistribution(d_missing),
        _OverrideMetadataDist(d_override_dir),
        importlib.metadata.PathDistribution(d_shadow_a),
        importlib.metadata.PathDistribution(d_shadow_b),
    ]
    monkeypatch.setattr("importlib.metadata.distributions", lambda: list(dists))
    idx = pkgs._get_distribution_index(use_cache=False)

    # Missing Name recorded eagerly in metadata_errors and error_by_dist_name
    assert len(idx.metadata_errors) == 1
    assert idx.metadata_errors[0]["reason"] == "missing_metadata"
    assert "synth-missing-name" in idx.error_by_dist_name

    # Override metadata property was called directly (not bypassed by wrapper)
    assert override_calls == 1
    ov_info = idx.by_normalized_name["synth-override-pkg"]
    assert ov_info.name == "synth-override-pkg"
    assert ov_info.version == "2.0.0"
    assert ov_info.requires == ("override-dep>=1.0",)
    assert ov_info.top_levels == ("synth_override_mod",)

    # by_normalized_name keeps the first shadowed dist, while module_to_dists keeps both
    assert idx.by_normalized_name["synth-shadow"].version == "1.0.0"
    assert [d.version for d in idx.module_to_dists["shadow_shared"]] == ["1.0.0", "2.0.0"]
    assert [d.version for d in idx.module_to_dists["shadow_only_a"]] == ["1.0.0"]
    assert [d.version for d in idx.module_to_dists["shadow_only_b"]] == ["2.0.0"]
    assert "synth_missing_mod" in idx.error_by_module


def test_lazy_top_levels_not_extracted_during_index_build(tmp_path, monkeypatch):
    site_dir = tmp_path / "site_lazy"
    dist_dir = _write_dist(
        site_dir,
        "synth-lazy-pkg",
        "1.0.0",
        top_levels=["synth_lazy_mod"],
        files={"synth_lazy_mod/__init__.py": "X = 1\n"},
    )
    top_level_reads = 0
    record_reads = 0

    class _TrackingPathDist(importlib.metadata.PathDistribution):
        def read_text(self, filename):
            nonlocal top_level_reads, record_reads
            if filename == "top_level.txt":
                top_level_reads += 1
            elif filename == "RECORD":
                record_reads += 1
            return super().read_text(filename)

    dist = _TrackingPathDist(dist_dir)
    monkeypatch.setattr("importlib.metadata.distributions", lambda: [dist])

    idx = pkgs._get_distribution_index(use_cache=False)
    assert "synth-lazy-pkg" in idx.by_normalized_name
    assert top_level_reads == 0
    assert record_reads == 0

    # Reading module_to_dists triggers extraction once and caches it.
    assert "synth_lazy_mod" in idx.module_to_dists
    assert top_level_reads == 1
    assert idx.by_normalized_name["synth-lazy-pkg"].top_levels == ("synth_lazy_mod",)
    assert top_level_reads == 1
