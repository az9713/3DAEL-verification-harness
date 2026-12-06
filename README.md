# 3DAEL v0.2 verification harness (proposed v0.2.1)

A standalone, non-mutating verification bundle for [3DAEL lab.html](https://github.com/az9713/3dael/blob/main/lab.html). Original Git blob SHA-1: `3a6e058f92a2c85e08354b6d5f3c9d31ba90cba5`. `lab.original.html` is byte-identical to the fetched GitHub blob; `lab.candidate.html` is the locally patched implementation. No write was performed to the original 3DAEL repository. This separate repository contains the verification implementation.

## Project links

- [Original 3DAEL repository](https://github.com/az9713/3dael) · [Live vocabulary handbook](https://az9713.github.io/3dael/)
- [Verification report source](index.html) · [Intended GitHub Pages URL](https://az9713.github.io/3DAEL-verification-harness/) (deployment not verified)
- [Recorded results](RESULTS.md) · [Evidence index](evidence/index.html) · [Publication status](publication-status.html)
- [Proposed upstream CI workflow](proposed-ci/3dael-verification.yml)

## Quick start (Git Bash, Linux, macOS)

From this directory:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows Git Bash: source .venv/Scripts/activate
pip install -r requirements.txt
python -m playwright install chromium  # Linux CI: add --with-deps
python tools/build_candidate.py
THREE_MODE=stub LAB_TARGET=candidate pytest -q --junitxml=evidence/local-stub.xml
# Real dependency (no CDN request in tests; serves pinned npm build locally):
npm install --no-save --ignore-scripts three@0.170.0
THREE_MODE=real THREE_MODULE=node_modules/three/build/three.module.js LAB_TARGET=candidate pytest -q --junitxml=evidence/local-real.xml
# Intentional red regression, exit 1 expected:
THREE_MODE=stub LAB_TARGET=original pytest -q -k stale_export
```

PowerShell: replace the activation command with `.venv\Scripts\Activate.ps1`; set environment variables via `$env:THREE_MODE='real'`, `$env:THREE_MODULE='node_modules/three/build/three.module.js'`, `$env:LAB_TARGET='candidate'`, then run `pytest` as above. To use system Chromium, set `CHROMIUM_PATH` to its executable. `LAB_OFFLINE=1` loads HTML into `about:blank`; in stub mode it inlines the test double via a data URL. This bypasses the sandbox's localhost restrictions and is not a production deployment check. Default is real mode; never silently falls back to a mock.

To explore manually, serve this directory (`python -m http.server 8000`), open `http://localhost:8000/lab.candidate.html`. The candidate still imports pinned Three.js from the CDN; network and WebGL required. The handbook link is not bundled. The build script refuses unknown upstream blob hashes, and refuses to overwrite its input. To produce a patch against the checkout use `python tools/build_candidate.py /path/to/lab.html lab.candidate.html`, then review `proposed.patch`. Do not blindly apply after upstream changes.

## Test architecture

- **Two modes:** Chromium + minimal Three API test double (DOM/state/logic), or Chromium + actual pinned Three/WebGL (same tests plus canvas pixel smoke). Stub mode draws nothing; its PNG files are UI-layout evidence only. Browser screenshots are per dimension and assignment, before judgment; JSON downloads are captured through Playwright and parsed from the actual Blob download.
- **Deterministic assignment:** inject `Math.random` values on the test page; test both sides, boundary values, and repeated outcomes. This verifies mapping, not statistical randomness or resistance to adversarial inspection. A judge can inspect browser JS; blind mode is pedagogical.
- **Scene probes:** response interception injects a read-only state snapshot, controlled time for motion oracles, and benchmark renderer-call trace. The source fixture itself is unchanged. Offline mode injects the same probes in a directly loaded document. It tests scene construction rather than subjective image quality. No probes are shipped in candidate HTML.
- **Coverage:** 24 criterion/side permutations; stale export; wrong/correct/abstain/reveal and repeated-vote scoring; linked drag, scroll zoom, reset, mobile overflow; two full crossover measurements and cancellation; assignment boundaries; one real-only screenshot smoke. All parameter fixtures live in `fixtures/`.
- **Evidence:** `evidence/<target>-<mode>/` contains screenshots, exported JSON and performance render traces. JUnit XML, console logs and exit codes are included for executed runs. Stub results do not demonstrate WebGL pixels, driver support, GPU timing, accessibility conformance, or browser/device portability.

## Defect and regression oracles

| Criterion | Objective oracle | Limitation |
|---|---|---|
| GEO-01 | segments 48×32 vs 7×5 | not a human silhouette rating |
| MAT-01 | roughness .65 vs .04 | no photometric calibration |
| LGT-01 | ball shadow enabled/disabled | does not prove visible shadow in pixels |
| CAM-01 | camera horizontal distance 6 vs 2.1 | not complete geometric frustum proof |
| ART-01 | cool box colors vs yellow/magenta | style is a specified teaching label |
| SPA-01 | ball center y=.75 vs 1.45 | analytic floor gap |
| ANI-01 | sinusoid vs step discontinuity | controlled time injection |
| PHY-01 | trajectory evaluated at t=.6, g=9.81 vs 3 | analytic motion, no physics engine |
| INT-01 | selector update reaches baseline, not defect | verifies state, not perceived color |
| UX-01 | overlay hidden/visible | no general usability score |
| PERF-01 | shared statistic on original; one renderer per benchmark window on candidate | real GPU validation still required |
| REQ-01 | scene group count 3 vs 2 | count does not establish visibility |

## Proposed changes

### Trial lifecycle

A trial ID increments on `next()`; criterion, assignment and judgment belong to that trial. Reset view/motion does not start a new trial. `currentJudgment` starts null; voting locks it and appends to history once. Reveal before a vote makes that trial unscorable. New trial clears the judgment and measurement but retains history. The ID is unique within the document session, not globally persistent. JSON `version` changes to `0.2.1`; add `trialId` at top level and within scored judgments. `trial` is null for an unjudged/revealed-only trial, including consecutive trials with the same criterion. History remains available and contains old revealed labels. No new persistent storage or telemetry. A completed performance record carries its own trial ID and camera/color metadata. For other dimensions `measurement` is null. Consumers should explicitly branch on version.

### PERF-01: sequential randomized crossover

Original: A and B are rendered in one requestAnimationFrame callback, then a global 28 ms CPU stall every fifth callback. Both panels report the same shared p95. Side-level causal attribution is impossible. The original appropriately forces all performance votes to inconclusive, but cannot fulfill the teaching comparison.

Candidate: use `Measure A and B`. A random draw independently selects ABBA or BAAB order (the test deliberately injects deterministic draws). Each of four blocks renders only its designated viewport; the other is not rendered during that window. Equal dimensions, frozen camera, same DPR and 20 warm-up renders precede 60 samples. A 28 ms busy-wait runs every fifth **defect-side** render; normal preview does not inject stalls. Monotonic callback-entry timestamps belong to intervals following the previous render in the same block; cross-block and warm-up intervals are discarded. Each side gets 120 intervals plus 120 CPU-side render durations, all exported. Both p50 and nearest-rank p95 are recomputed in tests; CPU p95 includes the injected busy-wait but excludes GPU completion. The renderer call trace is test-only. If a user resets, switches trial, hides/resizes page or changes controls mid-run, cancel the run. A/B votes require completed measurement; abstention is allowed without it. Measurement failure should be inconclusive, not forced winner. UI presents neutral A/B metrics, not the defect assignment until judgment or reveal. After voting, preserve the evidence used to judge; camera/color fields describe the measured state, not subsequent UI changes. Unjudged completed measurements are invalidated by relevant changes. No simultaneous comparison or claim of independent GPU timing.

For sorted intervals `x_(1) <= ... <= x_(n)`, p95 is `x_(ceil(.95*n))`. A positive difference between defect and baseline p95 is descriptive evidence only. No fixed FPS/p95 pass threshold is imposed in CI: load, vsync, software rendering, browser scheduling, GPU queue carryover, power/thermal state, compositor and refresh rate can confound the result. ABBA/BAAB controls linear order drift only approximately. Sample intervals are autocorrelated. For calibrated performance studies repeat independent sessions and randomize block order, report block-level differences and confidence intervals, use real GPUs and timer queries for GPU execution, and keep CPU-stall experiments distinct from GPU profiling. Browser measurement remains same-page, sequential isolation (not separate processes, GPU queues, or physical hardware).

### Mobile layout

Constrain the long dimension selector to its containing width (`max-width:100%; min-width:0`). The original test detects overflow at 390 px; candidate regression checks no horizontal document overflow. Other mobile sizes and touch gestures are not exhaustively verified.

## CI proposal

Copy the bundle to `verification/` in a local clone, then place `.github/workflows/3dael-verification.yml` at the root workflow path. It runs on PRs touching lab/verification and on manual dispatch; read-only permissions; pinned dependencies, real and stub jobs in one serial job, JUnit and screenshot artifacts, and a check that the original fails specifically on the stale assertion. It builds the candidate from the exact checked-out original; if the exact candidate has been adopted, it tests that file. Unknown upstream revisions fail closed so the test adapters and expected scene parameters get reviewed rather than silently testing stale code. This workflow is proposed, not installed or executed on GitHub. Do not deploy a new candidate until real mode passes and screenshots have been reviewed by a human. Optional next step: independent hardware benchmark job on a controlled runner and cross-browser/device matrix.

## Files

- `lab.original.html`, `lab.candidate.html`, `proposed.patch`, `tools/build_candidate.py`
- `tests/conftest.py`, `tests/test_lab.py`, `tests/test_visual_real.py`, `fixtures/`
- `requirements.txt`, `pytest.ini`, `proposed-ci/3dael-verification.yml`
- `RESULTS.md` and `evidence/` (actual execution records, labeled by mode)

## Publication status

This repository is the independent verification harness for [3DAEL](https://github.com/az9713/3dael). The report is `index.html`. The original full local release contains binary screenshots and the archive; the remote copy does not contain those binary assets or all original raw evidence. The core runnable harness is published, and selected original evidence is available. See the publication report for actual test limitations.
