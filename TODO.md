# TODO

Durable notes on features deliberately removed from the roadmap. Active and deferred work items are tracked under `.aw/records/backlog/` rather than in this file.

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
