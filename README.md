# FreshLens Vision

Double-click [Start_FreshLens.cmd](Start_FreshLens.cmd) on Windows with Python 3.12. Open [FreshLens Vision](http://127.0.0.1:3010/) and upload a photo, take one with the camera, or try the built-in sample. The first launch downloads Python dependencies. The bundled models run locally after setup. The server processes photos in memory.

Use even lighting and keep marks in focus. The scanner supports close-ups of oranges, potatoes, and tomatoes, and separates visible items in a pile or tray when it can distinguish them. Select a numbered box or use the buttons beneath the image to see an item's result. Crowding and occlusion can hide items. For red tomato trays the scanner also flags dark patches for inspection. A dark patch alone does not identify a disease. The model match score expresses agreement with training labels. It does not measure how much produce is affected, confirm a pathogen, or establish food safety.

| Produce | Supported findings |
| --- | --- |
| Orange peel | Citrus black spot, canker, citrus greening pattern, scab |
| Potato tuber | Black scurf, common scab, dry rot, soft rot, blackspot bruising |
| Tomato fruit | Bacterial spot, blossom-end rot, sunscald, catfacing, visible pest damage |

## BioVision infrared

Open **BioVision infrared** to attach a genuine NIR capture of the same produce with matching framing and orientation. This calculates BioVision's relative contrast between NIR and the RGB red channel. Capture alignment and controlled lighting matter. **Preview simulated NIR** creates an illustration from the RGB upload. It cannot measure infrared reflectance or reveal subsurface damage. Neither feature changes the RGB disease score.

The supplied BioVision folder contained a fusion architecture for freshness and shelf life. It did not contain a trained RGB–NIR disease checkpoint. A disease ensemble using measured NIR would need aligned, labelled RGB–NIR pairs and independent testing.

## Model and evaluation

Produce boxes use the bundled quantized Grounding DINO Tiny model through ONNX Runtime. Boxes identify the visible item. The separate RGB classifiers screen each crop for supported conditions. The model is distributed under Apache 2.0. [Grounding DINO Tiny](https://huggingface.co/IDEA-Research/grounding-dino-tiny) · [ONNX conversion](https://huggingface.co/onnx-community/grounding-dino-tiny-ONNX)

The RGB scanner averages scores from two classifiers. One uses embeddings from the bundled FreshLens MobileNetV2 encoder. The other uses visible colour and surface texture. Both were fitted on real labelled produce images. The split groups similar-looking images with a perceptual hash and groups neighbouring captures by filename in the West Java dataset. The source collections do not supply reliable specimen IDs for every image. The held-out results in [evaluation.json](models/evaluation.json) are internal dataset results. Retail accuracy and performance on out-of-scope conditions remain unverified.

## Stock decision and shelf life

The scan card gives a sale priority, a disease finding, and, for ambient tomatoes, a model estimate of the time to visible deterioration. The estimate defaults to room temperature and zero hours since arrival. Change those inputs under **Storage and time since arrival**. On a tray the estimate uses the shortest predicted time among tomatoes without a hold flag. The decision holds suspicious items for inspection and prioritizes short-life stock after inspection. The FruitLife model was trained on single-fruit photos. Accuracy on retail trays and coverage of the indicative range remain unverified. [FruitLife v1.6](https://doi.org/10.5281/zenodo.23859086) · [Shelf-life model evaluation](models/shelf-life-evaluation.json)

Potatoes use a storage-based quality estimate. The app subtracts time since arrival from a starting window of 7–14 days at room temperature or 21–35 days under cool, dark storage around 7°C with appropriate humidity. These reference windows assume sound potatoes at arrival. Potato photos screen for visible conditions separately. The result says **No visible disease detected** for views the classifier recognises as clear, and reports inconclusive views separately. [Utah State University Extension](https://extension.usu.edu/nutrition/research/potatoes) · [UC Davis Postharvest Center](https://postharvest.ucdavis.edu/produce-facts-sheets/potato)

Visual estimates concern product quality. Handle damaged or rotten produce according to applicable hygiene guidance. [FDA produce handling guidance](https://www.fda.gov/food/buy-store-serve-safe-food/selecting-and-serving-produce-safely)

The sample images in `static` come from the held-out split and were resized and re-encoded. They were selected among successfully classified examples for demonstration.

- Orange data and sample by Rauf et al., CC BY 4.0. [Citrus Fruits and Leaves](https://doi.org/10.17632/3f83gxmv57.2)
- Potato data and sample by Samiul Islam and Tanzila Afrin, CC BY 4.0. [PotatoCare](https://doi.org/10.17632/7vm7xskfg4.2)
- Tomato data by Appiah et al., CC BY 4.0. [TOM2024](https://doi.org/10.17632/3d4yg89rtr.1)
- Additional tomato data and the bacterial spot sample from Tomatica's West Java dataset, CC BY 4.0. [Tomato Fruit Disease](https://huggingface.co/datasets/tomatica/tomato-fruit-disease)
- MobileNetV2 encoder weights by Piyu12, Apache 2.0. [Freshness encoder](https://huggingface.co/Piyu12/fruit-veg-freshness-mobilenetv2)
- The RGB–NIR contrast formula comes from `compute_spectral_contrast_index` in the supplied BioVision code.

## Run from a terminal

```text
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 3010
```

To reproduce training, install `pyarrow`, `scipy`, and `scikit-learn`. Download the default citrus and potato parquet files and the raw TOM2024 parquet file from the Project-AgML mirrors. Save them in a single directory as `orange.parquet`, `potato.parquet`, and `tomato.parquet`. Run `python train.py PATH_TO_DIRECTORY`. The script downloads and caches the West Java tomato sample during the first run.

- [Citrus parquet](https://huggingface.co/datasets/Project-AgML/citrus_fruit_leaf_disease_classification/tree/refs%2Fconvert%2Fparquet/default/train)
- [Potato parquet](https://huggingface.co/datasets/Project-AgML/potato_disease_classification/tree/refs%2Fconvert%2Fparquet/default/train)
- [Raw TOM2024 parquet](https://huggingface.co/datasets/Project-AgML/TOM2024_disease_classification/tree/refs%2Fconvert%2Fparquet/raw/train)
