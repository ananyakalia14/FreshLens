# Sources and licence register

## Data and assets

| Source | Verification and use |
| --- | --- |
| [AgriFreshNET, Mendeley Data](https://data.mendeley.com/datasets/42m5tb7yv9/1) | Mendeley reports 14,500 stage-labelled RGB images with coarse shelf-life bands. The [NLM dataset catalogue](https://datasetcatalog.nlm.nih.gov/dataset?q=0003217543) records CC BY 4.0. Reference only. No data or weights bundled. |
| [DeepHS Fruit](https://github.com/cogsys-tuebingen/deephs_fruit), [HyVE Conv](https://github.com/cogsys-tuebingen/hyve_conv) | Repositories opened. Separate code, data, and weights permissions were not verified; none included. |
| [Living Optics hyperspectral fruit](https://huggingface.co/datasets/LivingOptics/hyperspectral-fruit) | The current card uses the licence label “other.” The master brief’s MIT assumption is not used. Review the data terms before reuse. |
| [Living Optics spatial-spectral ML](https://github.com/livingoptics/spatial-spectral-ml) | Repository and posted licence found. Reference only. |
| [MST++](https://github.com/caiyuanhao1998/MST-plus-plus) | Repository MIT licence found. No code, dataset or weights reused. |
| [MoFPI PIB study summary](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2202875&lang=2&reg=48), [Lok Sabha Q1773](https://sansad.in/getFile/loksabhaquestions/annex/183/AU1773_tyKJYF.pdf?source=pqals), [PIB PRID 2151371](https://www.pib.gov.in/PressReleaseshare.aspx?PRID=2151371&lang=2&reg=48) | Verified study summaries. The app cites fruit and vegetable chain-wide loss values. No source tables or artwork copied. |
| CIPHET and dark-store figures | Exact values were not verified against the supplied links for this release. They do not appear as facts in the app. |
| Demo batches, photos and layout | Original generated sample records and algorithmically drawn sample images, labelled simulated. Icons, dashboard chart code and printable reference card are created in this project. |

## Literature reviewed

- [arXiv 2601.13665](https://arxiv.org/abs/2601.13665) discusses CNN/LSTM/transformer fusion. [arXiv 2511.01449](https://arxiv.org/abs/2511.01449) concerns ordinal meta-learning for fruit freshness. Concepts only.
- [arXiv 2104.09808](https://arxiv.org/abs/2104.09808) accompanies DeepHS Fruit. [arXiv 2604.22788](https://arxiv.org/abs/2604.22788) discusses hyperspectral fruit ripeness and firmness.
- [arXiv 2405.12313](https://arxiv.org/abs/2405.12313) and [arXiv 2405.13331](https://arxiv.org/abs/2405.13331) concern spectral reconstruction. Reference only.
- [WSU sweet-cherry study](https://www.sciencedirect.com/science/article/pii/S2214289426001146) was located. It describes variable cold-chain conditions for cherries and does not validate the catalogue values.
- [TinyML date-fruit prototype](https://pmc.ncbi.nlm.nih.gov/articles/PMC10457898/) and [food shelf-life review](https://pmc.ncbi.nlm.nih.gov/articles/PMC11475079/) were located.
- Bhole Kesar mango citation, arXiv 2610.09726 and arXiv 2608.01202 were not verified to the brief’s descriptions. No claims depend on them.

## Direct software dependencies

| Component | Licence |
| --- | --- |
| Next.js, React, FastAPI, pytest | MIT |
| Uvicorn, NumPy, scikit-learn | BSD 3-Clause |
| Pillow | HPND family |
| OpenCV | Apache 2.0 |
| python-multipart | Apache 2.0 |
| httpx, ReportLab | BSD 3-Clause |
| TypeScript, Playwright | Apache 2.0 |
| SQLite | Public domain |

No pretrained weights, commercial ML APIs, or AGPL components are bundled. Dependency distributions retain their notices. A release bundle intended for redistribution should generate a resolved dependency inventory after installing the pinned versions.
