# TODO

Known issues and deferred improvements for future releases.

---

## Release-time actions (maintainer checklist)

### Confirm prior PyPI releases (`0.1.1`-`1.3.0`) are yanked and Zenodo DOI refreshed

pubrun <= 1.3.0 was published to PyPI under **BSD-3-Clause** before the project relicensed to
**Apache-2.0** (`v1.3.1` was tagged locally only and never published to PyPI), and earlier
releases (`v1.0.0`-`v1.3.0`) also carried erroneous placeholder citation metadata introduced by
automated tooling. The clean Apache-2.0 **1.4.0** release is now live on PyPI (`latest == 1.4.0`).
Confirm that every prior PyPI release (`0.1.1`-`1.3.0`) has been **yanked** so new installs
resolve to `1.4.0` (or newer) while existing pinned installs keep working.

Verification steps (maintainer / operator):
1. Confirm `1.4.0` (or the next published Apache-2.0 release) is live on PyPI.
2. Confirm `0.1.1`-`1.3.0` are yanked on PyPI (Manage -> each release -> Options -> **Yank**;
   do NOT delete).
3. Confirm `pip install pubrun` resolves to the latest Apache-2.0 release and yanked versions
   show the yanked banner on PyPI.
4. Confirm the GitHub Release triggered Zenodo to refresh concept DOI
   `10.5281/zenodo.20801582` to the clean Apache-2.0 archive.

---

## Deferred ideas

### Historical CHANGELOG em/en-dash cleanup

All user-facing files under `docs/` and top-level docs (`README.md`, `CONTRIBUTING.md`) are free
of Unicode em/en dashes. Historical entries in `CHANGELOG.md` predating that convention still
contain some em/en dashes and can be normalized in a future cleanup pass if desired.

### Runs directory index for fast `pubrun status`

When a user accumulates 500+ runs, `pubrun status` gets slow because it reads and parses
`manifest.json` (or `.pubrun.lock`) from every single run directory. A lightweight index
file (`.pubrun-index.json`) in the runs directory could cache the key metadata (`run_id`,
`status`, `started_at`, `script`, `exit_code`) so status queries are O(1) instead of O(n).

Deferred because most users clean regularly and will not hit 500 runs. Implement only after
benchmarking confirms >1s scan time at realistic run counts.

---

## Removed from Roadmap

### Determinism Tracking (`[capture.determinism]`)

**Removed.** Recording pseudorandom seeds (`random.getstate()`, `numpy.random.get_state()`,
`torch.manual_seed()`) was considered but rejected for the following reasons:

1. **Fragile detection**: Detecting which RNG libraries are in use requires probing
   optional imports (numpy, torch, tensorflow, jax) at runtime. Each has a different
   API surface, and versions change frequently.
2. **Locking seeds is harmful**: Overwriting user seeds would break scripts that
   intentionally use randomness for exploration. Recording-only is the only safe option.
3. **Recording-only has limited value**: If the user did not explicitly set a seed,
   recording the internal RNG state is useless for reproduction (the state is opaque
   and not portable across library versions).
4. **Better solved by the user**: One explicit `pubrun.register_seed(42)` call (or
   `pubrun.annotate(seed=42)`) is more explicit, safer, and requires no automatic
   detection.

Explicit seed recording shipped as `pubrun.register_seed()`, which writes
`determinism.registered_seeds` in `manifest.json`, while automatic seed detection and
seed locking remain rejected. The `[capture.determinism].depth = "off"` config key is
retained for forward compatibility but documented as "not yet implemented / reserved."

### `summary.txt` Generation (`[logging].write_summary`)

**Removed.** A human-readable glance file was planned but is superseded by:

- `pubrun status <run-id>`: shows the same information interactively.
- `pubrun show --basic`: produces a concise diagnostic summary.
- `manifest.json`: machine-readable and more complete.

Writing a redundant text file to every run directory adds disk I/O, increases the
run directory footprint, and provides no information not already available via the
CLI. The config key is retained as "not yet implemented / reserved" for users who
may want it in the future.
