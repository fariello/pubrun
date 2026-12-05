# pubrun overhead summary

Machines aggregated: 2
- `Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c`
- `Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c`

Versions aggregated: 2
- `1.3.1` (`3685a1b3`)
- `1.5.0` (`cea35032`)

Overhead is median wall time relative to the group baseline (a fresh Python process with no pubrun / no features).

| Machine | Version | Commit | Group | Scenario | Median (ms) | p95 (ms) | vs baseline | Overhead (ms) | Overhead (%) |
|---|---|---|---|---|---:|---:|---|---:|---:|
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | feature | feature-baseline | 241.37 | 262.29 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-baseline | 268.54 | 370.92 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | feature | feature-git | 343.1 | 360.89 | feature-baseline | 101.72 | 42.1 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-git | 408.82 | 495.56 | feature-baseline | 140.28 | 52.2 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | feature | feature-hardware | 352.91 | 375.73 | feature-baseline | 111.53 | 46.2 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-hardware | 483.47 | 623.13 | feature-baseline | 214.93 | 80.0 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | feature | feature-none | 361.01 | 378.04 | feature-baseline | 119.64 | 49.6 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-none | 426.54 | 549.05 | feature-baseline | 158.01 | 58.8 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | feature | feature-packages-full | 446.14 | 480.45 | feature-baseline | 204.77 | 84.8 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-packages-full | 527.21 | 697.3 | feature-baseline | 258.67 | 96.3 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | feature | feature-packages-imported | 356.56 | 402.24 | feature-baseline | 115.19 | 47.7 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-packages-imported | 519.4 | 735.73 | feature-baseline | 250.86 | 93.4 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-packages-transitive | 546.51 | 779.17 | feature-baseline | 277.97 | 103.5 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | feature | feature-resources-15s | 366.78 | 411.07 | feature-baseline | 125.41 | 52.0 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-resources-15s | 456.66 | 576.51 | feature-baseline | 188.13 | 70.1 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | feature | feature-resources-1s | 362.78 | 391.36 | feature-baseline | 121.41 | 50.3 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-resources-1s | 485.34 | 553.82 | feature-baseline | 216.81 | 80.7 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | feature | feature-resources-tree | 371.48 | 409.65 | feature-baseline | 130.1 | 53.9 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-resources-tree | 465.67 | 588.9 | feature-baseline | 197.13 | 73.4 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | feature | feature-subprocesses | 347.48 | 398.35 | feature-baseline | 106.1 | 44.0 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | feature | feature-subprocesses | 432.43 | 536.79 | feature-baseline | 163.89 | 61.0 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | hotpath | hotpath-open-baseline | 53.29 | 62.93 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | hotpath | hotpath-open-baseline | 57.76 | 71.29 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | hotpath | hotpath-open-hash-fallback | 198.93 | 254.12 | hotpath-open-baseline | 141.18 | 244.4 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | hotpath | hotpath-open-hash-stream | 235.69 | 277.62 | hotpath-open-baseline | 177.93 | 308.1 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | hotpath | hotpath-open-pubrun | 168.71 | 185.01 | hotpath-open-baseline | 115.42 | 216.6 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | hotpath | hotpath-open-stat | 185.06 | 220.0 | hotpath-open-baseline | 127.3 | 220.4 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | hotpath | hotpath-print-baseline | 21.66 | 23.96 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | hotpath | hotpath-print-baseline | 27.48 | 32.55 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | hotpath | hotpath-print-tee | 218.2 | 238.84 | hotpath-print-baseline | 196.54 | 907.4 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | hotpath | hotpath-print-tee | 258.2 | 316.64 | hotpath-print-baseline | 230.72 | 839.5 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | hotpath | hotpath-register-hash | 237.51 | 272.24 | hotpath-open-baseline | 179.75 | 311.2 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | hotpath | hotpath-register-stat | 165.56 | 233.18 | hotpath-open-baseline | 107.8 | 186.7 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | io_baseline | io-baseline-devnull | 39.09 | 45.83 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | io_baseline | io-baseline-devnull | 56.93 | 64.97 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | io_baseline | io-baseline-devshm | 49.04 | 55.49 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | io_baseline | io-baseline-devshm | 66.14 | 75.37 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | io_baseline | io-baseline-tmpdir | 51.71 | 59.63 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | io_baseline | io-baseline-tmpdir | 63.54 | 73.74 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | startup | baseline-noop | 18.27 | 21.56 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | startup | baseline-noop | 16.42 | 21.64 | - | - | - |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | startup | import-auto | 162.76 | 172.75 | baseline-noop | 144.5 | 791.1 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | startup | import-auto | 142.35 | 174.93 | baseline-noop | 125.93 | 766.9 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | startup | import-minimal | 113.0 | 137.86 | baseline-noop | 94.74 | 518.7 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | startup | import-minimal | 76.57 | 102.56 | baseline-noop | 60.15 | 366.3 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | startup | import-noauto | 102.75 | 119.46 | baseline-noop | 84.48 | 462.5 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | startup | import-noauto | 77.51 | 104.71 | baseline-noop | 61.09 | 372.0 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | startup | import-noconsole | 160.79 | 174.77 | baseline-noop | 142.52 | 780.3 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | startup | import-noconsole | 168.54 | 203.73 | baseline-noop | 152.12 | 926.4 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.3.1 | 3685a1b3 | startup | import-nopatch | 143.41 | 158.12 | baseline-noop | 125.14 | 685.1 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | startup | import-nopatch | 160.31 | 204.79 | baseline-noop | 143.89 | 876.3 |
| Linux/Intel(R) Core(TM) i7-6800K CPU @ 3.40GHz/12c | 1.5.0 | cea35032 | startup | startup-auto-default | 327.76 | 386.36 | baseline-noop | 311.34 | 1896.0 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-baseline | 248.7 | 263.56 | - | - | - |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-git | 533.41 | 564.8 | feature-baseline | 284.7 | 114.5 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-hardware | 535.82 | 566.62 | feature-baseline | 287.11 | 115.4 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-none | 526.2 | 590.74 | feature-baseline | 277.49 | 111.6 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-packages-full | 634.15 | 704.94 | feature-baseline | 385.44 | 155.0 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-packages-imported | 702.5 | 770.04 | feature-baseline | 453.8 | 182.5 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-packages-transitive | 703.55 | 768.77 | feature-baseline | 454.85 | 182.9 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-resources-15s | 538.66 | 572.82 | feature-baseline | 289.96 | 116.6 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-resources-1s | 538.09 | 584.32 | feature-baseline | 289.39 | 116.4 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-resources-tree | 530.03 | 577.32 | feature-baseline | 281.32 | 113.1 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | feature | feature-subprocesses | 533.22 | 594.86 | feature-baseline | 284.52 | 114.4 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | hotpath | hotpath-open-baseline | 126.26 | 155.93 | - | - | - |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | hotpath | hotpath-open-hash-fallback | 353.67 | 395.86 | hotpath-open-baseline | 227.41 | 180.1 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | hotpath | hotpath-open-hash-stream | 364.06 | 401.0 | hotpath-open-baseline | 237.8 | 188.3 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | hotpath | hotpath-open-stat | 331.86 | 366.63 | hotpath-open-baseline | 205.6 | 162.8 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | hotpath | hotpath-print-baseline | 49.35 | 64.42 | - | - | - |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | hotpath | hotpath-print-tee | 375.14 | 435.95 | hotpath-print-baseline | 325.79 | 660.1 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | hotpath | hotpath-register-hash | 369.22 | 410.98 | hotpath-open-baseline | 242.96 | 192.4 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | hotpath | hotpath-register-stat | 338.2 | 381.8 | hotpath-open-baseline | 211.94 | 167.9 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | io_baseline | io-baseline-devnull | 98.52 | 116.17 | - | - | - |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | io_baseline | io-baseline-devshm | 108.69 | 130.44 | - | - | - |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | io_baseline | io-baseline-tmpdir | 107.14 | 125.13 | - | - | - |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | startup | baseline-noop | 43.45 | 56.01 | - | - | - |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | startup | import-auto | 326.14 | 422.49 | baseline-noop | 282.69 | 650.6 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | startup | import-minimal | 146.83 | 173.76 | baseline-noop | 103.38 | 237.9 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | startup | import-noauto | 142.81 | 163.52 | baseline-noop | 99.36 | 228.7 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | startup | import-noconsole | 321.1 | 353.96 | baseline-noop | 277.65 | 639.0 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | startup | import-nopatch | 324.28 | 357.58 | baseline-noop | 280.83 | 646.3 |
| Linux/Intel(R) Xeon(R) Gold 5118 CPU @ 2.30GHz/24c | 1.5.0 | cea35032 | startup | startup-auto-default | 516.06 | 633.38 | baseline-noop | 472.61 | 1087.7 |
