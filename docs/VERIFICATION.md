# Verification record

Verified 10 December 2026 on Windows with Node 24.18.0, Python 3.13.14, installed FastAPI 0.115.0, Starlette 0.52.1, Uvicorn 0.30.0 and scikit-learn 1.9.0. Browser tests used the installed Google Chrome and Playwright.

| Check | Result |
| --- | --- |
| Pytest | 9 passed. Covers the batch workflow and retry idempotency, image and metadata privacy, the inference contract, import rollback and deduplication, Studio export and grouping, role and event admission, simulation reproducibility, and packaged PWA routes. The installed legacy FastAPI emitted two deprecation warnings. |
| 390 px Chrome workflow | Passed. Drove actual browser controls against the ASGI application using Playwright request routing and a pipe bridge. Covered registration, quality forecast, digital twin, WhatsApp link, action outcome, IndexedDB outage/replay, Hindi navigation, simulation and report. Observed no page exceptions or horizontal page overflow on tested routes. |
| User interface review | Reviewed the 390 px dashboard rendering and added mobile rows that surface the expiry, gap and action together. Checked visible control labels on the browser-tested route. |
| Source and config checks | Python compilation, JavaScript syntax checks, and Docker Compose configuration parsing passed. |
| Reference card | Rendered the one-page A6 PDF, checked the layout and decoded marker ID 17 from the raster. |
| Defensive review | Reviewed role boundaries, demo tenancy, same-site write checks, integration token, bounded image/CSV handling, provenance checks, label-group separation, and destructive-data confirmation. |
| Next.js production build and type check | Blocked. This workspace could not resolve the npm registry, and Next.js and TypeScript were unavailable locally. |
| Real socket startup and Docker | Blocked. Windows sandbox denied loopback connections and access to the Docker daemon. API and browser flow were checked without socket networking. |
| Lighthouse, axe, live mobile camera and full service-worker lifecycle | Unmeasured. The browser run exercised browser rendering and offline replay with service workers disabled for the in-process HTTP bridge. |
| ML accuracy, interval calibration, temporal or spectral advantage | Unmeasured. No verified longitudinal dataset with spoilage dates was available. The release report is `ml/reports/metrics.json`. |
