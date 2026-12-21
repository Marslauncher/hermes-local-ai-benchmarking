# Galahad (Mac A) Magnitude 0.3.46 recovery and full retest

The previous native Hermes tests ended at session creation, before a model API call, because macOS could not read an iCloud-only runtime catalog, locale and plug-in files. The exact Hermes commit was checked out into non-synchronized local storage and 32,498 tracked files were checked. Model, runtime and fixture hashes were retained, with the original memory cap and reserve. Production restoration was verified.

## Matched 64K intelligence pilot

| Effort | Previous correct / 54 | Retest correct / 54 | Retest accuracy (%) | Previous decode (tok/s) | Retest decode (tok/s) |
|---|---:|---:|---:|---:|---:|
| Low | 46 | 46 | 85.19 | 41.55 | 39.99 |
| High | 40 | 40 | 74.07 | 41.86 | 40.82 |

Provider timing is the median across all 54 independently graded responses per panel. Off and Medium are accepted requests with unverified distinct effective controls.

## Native Hermes fixtures

| Fixture | Previous | Retest | Wall time (s) | Provider calls |
|---|---|---|---:|---:|
| inventory | Gateway failure | Pass | 41.44 | 4 |
| dependency-stages | Gateway failure | Pass | 69.10 | 7 |

The structured tool round trip passed. Both fixtures passed the independent acceptance criteria and preserved the original fixture files. Dependency stages also verified a real child session and child receipt. The complete retest finished with normal memory pressure and the standalone 524,288-token production endpoint ready with weights released.

[Structured recovery and execution evidence](dec21-galahad-local-retest.json) · [Low case metrics](../intelligence/reasoning-mac-a-nano-magnitude0346-local-retest-low.json) · [High case metrics](../intelligence/reasoning-mac-a-nano-magnitude0346-local-retest-high.json) · [Previous qualification](dec21-final-results.md)
