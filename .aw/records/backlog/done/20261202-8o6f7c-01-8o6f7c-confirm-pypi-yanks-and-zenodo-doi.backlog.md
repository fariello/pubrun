- Id: 8o6f7c
- Status: done
- Set: 8o6f7c
- Work-Kind: chore
- Priority: medium
- Summary: Confirm prior PyPI releases (0.1.1-1.3.0) are yanked and Zenodo DOI is refreshed
- Short-Description: Confirm prior PyPI releases (0.1.1-1.3.0) are yanked and Zenodo DOI is refreshed

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-03 done (aw set): Verified via PyPI JSON API (1.4.0 live Apache-2.0; 0.1.1-1.3.0 all yanked) and Zenodo API (records/24576981 v1.4.0 apache2.0, conceptdoi 10.5281/zenodo.20801392); updated repo citation surfaces from v1.2.0 DOI 20801582 to concept DOI 20801392.
- 2026-12-02 created (aw backlog): Migrated from TODO.md Release-time actions (maintainer checklist) per backlog item t9vqol

## Context

`pubrun <= 1.3.0` was published to the Python Package Index (PyPI) under the BSD-3-Clause license before the project relicensed to Apache-2.0. Tag `v1.3.1` was created locally only and was never published to PyPI. Earlier releases (`v1.0.0` through `v1.3.0`) also carried erroneous placeholder citation metadata introduced by automated tooling. Apache-2.0 release `1.4.0` is live on PyPI (`latest == 1.4.0`).

This record was migrated from `TODO.md` (`Release-time actions (maintainer checklist)`) under graduated backlog item `t9vqol` so the verification checklist remains visible in `aw attention`.

## Maintainer verification steps

1. Confirm that `1.4.0` (or a newer Apache-2.0 release) is live on PyPI.
2. Confirm that releases `0.1.1` through `1.3.0` are yanked on PyPI (`Manage -> each release -> Options -> Yank`). Do not delete those releases, so new installs resolve to `1.4.0` or newer while existing pinned installs keep working.
3. Confirm that `pip install pubrun` resolves to the latest Apache-2.0 release and that yanked versions show the yanked banner on PyPI.
4. Confirm that the GitHub Release triggered Zenodo to refresh concept Digital Object Identifier (DOI) `10.5281/zenodo.20801582` to the Apache-2.0 archive.

## Acceptance criteria

- The maintainer confirms all four verification steps above on PyPI and Zenodo.
- The maintainer transitions this backlog record to `done` with `aw backlog set done 8o6f7c --message "<confirmation summary>"`.
