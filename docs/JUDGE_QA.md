# Judge questions

| Question | Answer |
| --- | --- |
| 1. What are you predicting? | Time until the first recorded sign of visible deterioration, used as a quality planning signal. |
| 2. Can a phone measure internal rot? | RGB cannot directly measure all internal damage. The prototype uses external observations and context. |
| 3. Is this model trained? | The shipped model is an untrained, deterministic heuristic. |
| 4. Is P10–P90 calibrated? | The current band is illustrative. Empirical coverage is recorded as unmeasured. |
| 5. What makes it temporal? | A usable current photo is compared with the earliest usable photo of the same batch and origin. |
| 6. How do you handle a photo in bad light? | Exposure and detail checks lower confidence or request inspection. Severe brightness or framing changes disable the comparison. |
| 7. Must employees scan every batch repeatedly? | Receiving creates the record once. Context and zone feeds can update the plan. Inspections are triggered by risk and uncertainty. |
| 8. What is the sellability gap? | Expected time to sell current stock minus remaining estimated quality life. Zero demand is shown separately. |
| 9. Why would cold storage win? | The engine compares expected contribution with available capacity, the estimated quality gain and a storage cost assumption. |
| 10. How do markdowns work? | Candidate discounts are filtered through a price floor derived from configurable margin and maximum discount. |
| 11. Can the system automatically donate stock? | The application records suggested and completed actions. Staff decide suitability and follow their procedures. |
| 12. Where does demand come from? | The receiving operator enters an assumption. Recorded sales can update the daily rate. |
| 13. Is savings evidence real? | Store-policy and impact values are simulations. Actual disposal is recorded separately. |
| 14. How is FIFO compared with FEFO? | They use identical random scenarios. FEFO orders by predicted expiry and can apply a near-expiry markdown. |
| 15. What prevents train/test leakage? | Studio emits a batch-first group split, and the evaluator rejects conflicting assignments and identical photos across groups. |
| 16. Why not train from the public RGB data alone? | Approximate bands and stage labels do not establish calibrated remaining life for repeated specimens in a store. |
| 17. What do spectral CSVs do? | They persist wavelength-channel readings for a later evaluation. The current model uses no spectral inference. |
| 18. Is CCTV connected? | No feed is connected. Phone capture, CSV upload and inventory event ingestion work independently. |
| 19. Is this live across real stores? | Two seeded stores and four zones support the demo. Real identity, tenancy and integrations need deployment work. |
| 20. What is the next experiment? | Collect grouped local time-lapse labels and run matched single-RGB, temporal-RGB and temporal-plus-environment ablations. |
