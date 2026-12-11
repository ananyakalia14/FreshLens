# FreshLens remote verification
10 December 2026

## App and build
The FreshLens prototype was reopened in a remote Linux workspace. The audit found a narrow-screen overflow in the batch form. The checked source gives the date and time control a full row on phones and advances the service-worker cache version so existing installations can pick up the CSS change. The web dependency lockfile is included.

Next.js 16.5.1 compiled a production build and TypeScript passed. All 9 Python tests passed with the declared requirements. The production Next.js server proxied real FastAPI requests and the separate inference process returned 200 on three scan requests.

Chromium 158.0.8127.0 rendered the desktop and 390 px mobile layouts. The test confirmed an activated service worker, reloaded the scan screen while offline, queued a scan, and verified automatic replay and a second observation on the batch timeline. It also tested file upload, FEFO simulation, and Model Lab. Captures use simulated stock data.

Lighthouse 13.8.0 mobile results for the Operations page are 97 performance, 100 accessibility, 100 best practices and 100 SEO. These are lab scores from one run. The report includes the full audit.

Docker Compose v5.8.1 validated the YAML. Startup was blocked by unavailable access to the Docker daemon. The hosted headless Chromium build did not produce a virtual camera stream. Physical-camera behaviour remains unverified.

## Independent FruitLife test
This experiment uses the published CIELAB colour and per-frame area measurements derived from photos, together with consensus interval labels for entry into spoilage stage 2. It compares the same 103 pre-stage-2 test observations from 16 held-out specimens. Splits are by physical specimen and contain 20 training, 8 calibration and 16 test specimens. Error is mean absolute error against each transition interval midpoint, weighted equally by specimen.

| Inputs | Test error | Specimens with full interval containment at all scored frames | Calibrated half-width before clipping |
| --- | ---: | ---: | ---: |
| Age + species + storage | 0.78 days | 15/16 | 2.45 days |
| Same inputs + current photo | 0.75 days | 15/16 | 2.62 days |
| Same inputs + current and earliest photos | 0.81 days | 15/16 | 2.77 days |

Adding an earlier photo did not improve error in this split. The paired specimen bootstrap interval for its improvement was -0.13 to 0.01 days. For nominal 80% coverage, the test observed full containment for 15 of 16 specimens, with wide intervals. The app still uses its labelled demo heuristic. These experimental results do not validate production predictions.

Data from Raisi and Azarkhordad, FruitLife v1.6, Zenodo, CC BY 4.0. [Dataset and source files](https://doi.org/10.5281/zenodo.23859086). Source checksums and model split are in fruitlife-results.json. The evaluator requires the three published CSVs listed in its source.
