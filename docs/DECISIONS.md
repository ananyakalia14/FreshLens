# Build decisions

| Decision | Reason |
| --- | --- |
| Create a new FreshLens project | The supplied workspace contained no FreshLens checkout, and the searched GitHub context did not identify an existing project to change. |
| Use FastAPI and Python SQLite as the persistence owner | It provides one durable store and the same app behavior with or without npm. The demo uses a compact event record plus media table. Prisma and Postgres migration are future work. |
| Keep a Next.js App Router entry and a shared browser client | npm downloads and loopback were blocked in the build environment. The App Router shell and rewrites are supplied. The Python shell loads the same UI assets without package duplication. Tailwind, shadcn/ui, Recharts and next-intl were replaced with direct CSS, browser components, SVG charts and a bilingual message map. |
| Perform deterministic coordination | The coordinator loads batch history and zone records, calculates stock risk, scores interventions and returns the ranking. It uses no LLM or paid API and cannot invent a figure. |
| Keep the forecast in demo mode | Public coarse stage labels cannot establish performance for first visible spoilage, temporal gain, or calibrated shelf-life intervals. There were no verified grouped longitudinal records available. |
| Use CPU ridge regression in the evaluation workflow | The evaluator runs without a GPU, requires verified labelled time-lapse data, and compares the three requested input combinations on identical splits. The online service retains the heuristic until a validated inference artifact is integrated. |
| Use paired, seeded simulation | Both policies see identical lot arrivals, latent expiry, prediction noise, and demand draws. Price elasticity affects sell-through only through the FEFO markdown scenario. Closing inventory is reported separately. |
| Keep the camera adapter explicit | Phone uploads and batch CSV/event ingestion function. The camera event envelope reserves a source type. No CCTV stream is connected and no spectral device is required. |
| Treat impact as a scenario | Procurement cost exposure and simulated contribution are separate from measured savings. Replenishment review is advisory. Staff record real outcomes for later evaluation. |
| Treat access as local demo roles | Shared records and role switching make judging simple. Localhost is the default. Production staff identity, tenancy and access logging require a separate deployment design. |

The web release listing reported Next.js 16.5.1 and React/React DOM 19.3.1. PyPI listed FastAPI 0.166.0 and Uvicorn 0.56.0. The Windows verification ran with the already-installed platform dependencies as recorded in VERIFICATION.md.
