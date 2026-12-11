# FreshLens architecture

The browser talks to one origin. The Next.js App Router and the Python launcher load the same browser assets. The retail API owns state and supplies the offline-safe endpoint contracts.

```mermaid
flowchart TD
    UI["Operations, scan, and Studio"]
    Queue["IndexedDB capture queue"]
    API["FastAPI retail API"]
    ML["Inference service"]
    DB["SQLite events and media"]
    Reports["Model report files"]
    UI --> API
    UI --> Queue
    Queue -->|"Replay when online"| API
    API -->|"Validated image and context"| ML
    API --> DB
    API --> Reports
```

A receiving record stores the batch identity, original zone and supplier. Inventory, observations, transfers, action outcomes and spoilage are timestamped events. The projection selects the latest available prediction and uses logger readings aligned to the recorded storage path. Simulated temperature records are excluded from real batches.

The decision coordinator starts with stock and the current forecast, calculates the gap to expected sell-through, compares feasible interventions, and sorts by predicted expiry. Retrying a capture or integration event reuses its supplied ID. Site staff record any physical action separately.

The retail API re-encodes image pixels to remove metadata before storing them or sending them to inference. The service returns ordered illustrative RSL bounds, quality context, a risk score and its model identity. The retail API can run the same heuristic locally when the service is unavailable.

The offline queue persists individual capture payloads and retries them while the app is open. The service worker stores only the app shell and public assets. The latest API snapshot is stored in IndexedDB for offline context.
