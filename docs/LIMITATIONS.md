# Limitations

- The displayed remaining quality life, risk and P10/P50/P90 bands are deterministic heuristics. They are untrained and uncalibrated. RGB images cannot reveal all internal damage. The prototype does not assess edibility, contaminants or food safety.
- Significant blur, poor light and framing changes can limit the forecast. Occlusion is represented by a low-detail proxy, not segmentation. The ArUco detector identifies marker 17 when OpenCV is available. Grey and colour patches guide consistent capture. A printed patch is not a measured reflectance standard.
- The forecast includes zone logger samples around recorded storage history. Sparse samples can miss short excursions. Transport events record notes and past times; the counterfactual exposes an editable exposure duration and cooling assumption. Causal effects are unproven.
- Recorded disposal is available as an outcome. Counterfactual waste avoided and contribution are simulated. Donation, transfer, and disposal require site procedures and staff checks. FreshLens has no capacity or donor-system integration.
- The visual-quality heuristic does not provide Grad-CAM or ONNX weights. Spectral CSVs are stored. CCTV, spectral reconstruction tests and trained deep backbones remain integration or research work.
- In-app Hindi covers all core screens and navigation. The mandatory English model banner, standardized CSV headers and JSON field keys remain English, and API error payloads may be English. Marathi and voice prompts are deferred.
- Offline observations sync while the app is open and online. The full cached shell lifecycle and live phone camera permissions were not verified in this sandbox.
- Demo roles deliberately allow role switching and share a local dataset. EXIF/GPS removal and size checks are implemented. Capturing people, labels or identifiable information remains an operator responsibility. Access isolation and India DPDP compliance have not been certified.
- No public deployment was performed. Next.js dependency installation/build and Docker launch were blocked in the workspace. See VERIFICATION.md.
