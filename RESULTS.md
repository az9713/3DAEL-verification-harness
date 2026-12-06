# Execution report

## Final test run (2026-12-05 US local date)

Environment: Chromium 144.0.7559.96, Python 3.13, Playwright 1.57.0, pytest 9.0.2, Linux sandbox, 1100x850 DPR 1. Offline document injection (`LAB_OFFLINE=1`); Three.js API test double (`THREE_MODE=stub`), not genuine rendering. The source snapshot is byte-identical to upstream blob `3a6e058f92a2c85e08354b6d5f3c9d31ba90cba5`.

| Target | Passed | Failed | Skipped | Exit | Actual time |
|---|---:|---:|---:|---:|---:|
| Original + stub | 26 | 2 | 4 | 1 | 15.96s |
| Candidate + stub | 31 | 0 | 1 | 0 | 29.86s |
| Candidate + real Three.js, focused stale regression | 0 | 0 | 0 | 1 (1 setup error) | 21.36s |

The original fails precisely `test_stale_export` (old judgment appears in a new unjudged trial) and `test_drag_zoom_reset_and_mobile` (horizontal overflow). All 24 criterion/assignment combinations pass in each final stub suite. Candidate benchmark tests pass for both assignments; cancellation, scoring, reset, randomization boundary, mobile viewport and downloads pass. The original skips the three candidate-only benchmark tests and one real-only visual test. The candidate skips only the real-only visual smoke.

The earlier HTTP-navigation attempts failed with Chromium `ERR_BLOCKED_BY_ADMINISTRATOR`; direct document injection resolved offline state-machine execution. Direct GitHub raw fetch failed DNS. The real Three.js module could not be loaded in the sandbox (initialization timed out; no genuine render). Separate direct Chromium canvas check returned `false` for `getContext('webgl2')`. The real renderer suite, pixel oracle, actual 3D screenshots, production deployment, Safari/Firefox/mobile touch behavior, and GitHub Actions workflow remain **unverified**. No CI or repository changes made. `evidence/real-attempt.log` records the setup error; it predates the final CSS/measurement adjustments, so it is not a final real-mode result.

## Measurement results: offline CPU-stall demonstration only

| Order | Defect side | A frame p95 ms | B frame p95 ms | A CPU p95 ms | B CPU p95 ms |
|---|---|---:|---:|---:|---:|
| ABBA | A | 28.5 | 17.7 | 28.0 | 0.1 |
| BAAB | B | 17.8 | 28.5 | 0.1 | 28.1 |

Each side: 120 intervals and 120 CPU durations; four 80-render blocks (20 warm-up, 60 measured). Tests recomputed percentiles and verified ordered renderer-call traces. No fixed timing threshold in CI; these observed values are not universal and not a GPU benchmark. A/B assignment and order in the tests are deterministic; production draws separately. See `evidence/candidate-stub/benchmark-0.json`, `benchmark-1.json` and `benchmark-trace-*.json`.

## Reproduction

```bash
CHROMIUM_PATH=/usr/bin/chromium LAB_OFFLINE=1 THREE_MODE=stub LAB_TARGET=original pytest -q --junitxml=evidence/original-stub.xml
CHROMIUM_PATH=/usr/bin/chromium LAB_OFFLINE=1 THREE_MODE=stub LAB_TARGET=candidate pytest -q --junitxml=evidence/candidate-stub.xml
```

The original red run is intentionally nonzero. Candidate is green in stub mode only. Real mode is fail-closed. During development, the suite found a candidate scoping issue (fixed), plus test races involving non-atomic metric reads and full-page screenshot resize invalidating a measurement (fixed). The final logs and evidence supersede those preliminary runs. Screenshots in the `*-stub` directories have intentionally blank canvases: UI evidence, not actual 3D visualization. The full-page benchmark screenshot is after scoring; viewport-only `benchmark-blind-*` capture is before scoring to avoid resize side effects.
