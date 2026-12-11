"""SigLIP ViT-B/16 zero-shot produce recognition, disease screening, and shelf-life profiles."""

from functools import lru_cache
from threading import Lock

import numpy as np
from PIL import Image

MODEL_ID = "google/siglip-base-patch16-224"
LOCK = Lock()

# (display_name, category, room_days, cold_days, storage_tip)
PRODUCE_PROFILES = {
    "tomato": (
        "Tomato", "vegetable", 6.0, 10.0,
        "Store stem-side down at room temperature; refrigerate only when fully ripe.",
    ),
    "orange": (
        "Orange", "fruit", 10.0, 24.0,
        "Keep in a cool, airy bowl for up to 10 days or refrigerate in the crisper for 3+ weeks.",
    ),
    "potato": (
        "Potato", "vegetable", 18.0, 28.0,
        "Keep in a cool, dark, ventilated basket—avoid the fridge and keep away from onions.",
    ),
    "banana": (
        "Banana", "fruit", 5.0, 6.0,
        "Hang at room temperature away from direct sun; refrigerate only when ripe.",
    ),
    "onion": (
        "Onion", "vegetable", 21.0, 30.0,
        "Store whole onions in a dry, well-ventilated mesh bag or basket out of direct light.",
    ),
    "apple": (
        "Apple", "fruit", 7.0, 28.0,
        "Refrigerate in the crisper drawer; keep away from leafy greens.",
    ),
    "carrot": (
        "Carrot", "vegetable", 5.0, 21.0,
        "Trim leafy tops if attached and store in a perforated bag in the fridge crisper.",
    ),
    "cucumber": (
        "Cucumber", "vegetable", 4.0, 10.0,
        "Wrap loosely in a dry paper towel inside the fridge; keep away from tomatoes.",
    ),
    "bell-pepper": (
        "Bell Pepper", "vegetable", 4.0, 11.0,
        "Keep dry and unwashed in the fridge crisper drawer; wash right before slicing.",
    ),
    "eggplant": (
        "Eggplant", "vegetable", 4.0, 8.0,
        "Best used within a few days at cool room temp or stored briefly in the fridge.",
    ),
    "okra": (
        "Okra", "vegetable", 3.5, 7.0,
        "Keep completely dry in a breathable paper bag in the fridge; moisture causes sliminess.",
    ),
    "spinach": (
        "Spinach", "herb", 2.0, 6.0,
        "Wrap in a dry paper towel inside an airtight container in the fridge.",
    ),
    "coriander": (
        "Coriander", "herb", 2.0, 6.0,
        "Stand stems in a jar with 1 inch of water and cover loosely in the fridge.",
    ),
    "green-chilli": (
        "Green Chilli", "vegetable", 6.0, 14.0,
        "Remove stems and store dry in a lined container in the fridge for up to 2 weeks.",
    ),
    "mango": (
        "Mango", "fruit", 6.0, 12.0,
        "Ripen at room temperature until slightly soft, then refrigerate to hold freshness.",
    ),
    "guava": (
        "Guava", "fruit", 5.0, 10.0,
        "Ripen on the counter; refrigerate once fragrant and slightly yielding.",
    ),
    "papaya": (
        "Papaya", "fruit", 5.0, 9.0,
        "Keep at room temp until mostly yellow, then refrigerate and eat within 3 days.",
    ),
    "lemon": (
        "Lemon", "fruit", 10.0, 24.0,
        "Store in a sealed bag or container in the fridge to keep them juicy for 3–4 weeks.",
    ),
    "lime": (
        "Lime", "fruit", 8.0, 21.0,
        "Keep in the fridge crisper drawer to prevent yellowing and drying.",
    ),
    "broccoli": (
        "Broccoli", "vegetable", 2.5, 8.0,
        "Keep unwashed in a loosely wrapped bag in the fridge crisper.",
    ),
    "cauliflower": (
        "Cauliflower", "vegetable", 3.0, 10.0,
        "Store stem-side down in a perforated bag in the fridge to prevent moisture pooling.",
    ),
    "cabbage": (
        "Cabbage", "vegetable", 6.0, 21.0,
        "Keep whole and unwashed in the fridge crisper; peel outer leaves only when cooking.",
    ),
    "garlic": (
        "Garlic", "vegetable", 30.0, 45.0,
        "Keep whole bulbs in a dry, cool, ventilated spot—avoid the fridge.",
    ),
    "ginger": (
        "Ginger", "vegetable", 10.0, 24.0,
        "Wrap unpeeled ginger in a paper towel inside a resealable bag in the fridge.",
    ),
    "grapes": (
        "Grapes", "fruit", 3.0, 10.0,
        "Refrigerate unwashed in a ventilated container; rinse right before eating.",
    ),
    "strawberry": (
        "Strawberry", "fruit", 1.5, 5.0,
        "Remove any bruised berries immediately and store unwashed on a paper towel in the fridge.",
    ),
    "watermelon": (
        "Watermelon", "fruit", 10.0, 14.0,
        "Keep whole melons cool; once cut, cover tightly and refrigerate for 3–4 days.",
    ),
    "avocado": (
        "Avocado", "fruit", 4.0, 8.0,
        "Ripen on the counter; refrigerate as soon as it yields to gentle pressure.",
    ),
    "pomegranate": (
        "Pomegranate", "fruit", 10.0, 30.0,
        "Store whole in a cool dry place or refrigerate for up to a month.",
    ),
    "mushroom": (
        "Mushroom", "vegetable", 2.0, 6.0,
        "Store in a breathable paper bag in the fridge; avoid sealed plastic.",
    ),
    "peas": (
        "Green Peas", "vegetable", 2.5, 7.0,
        "Keep unshelled pods in a perforated bag in the fridge crisper.",
    ),
    "pumpkin": (
        "Pumpkin", "vegetable", 20.0, 30.0,
        "Store whole in a cool, dry spot; once cut, wrap tightly and refrigerate for 4–5 days.",
    ),
}

PRODUCE_PROMPTS = {
    "tomato": [
        "a photo of a red or unripe tomato vegetable with smooth glossy skin",
        "a close-up of fresh, bruised, or diseased tomatoes",
        "a tomato on a counter, tray, or crate",
    ],
    "orange": [
        "a photo of a citrus orange fruit with dimpled orange peel",
        "a close-up of a navel orange or mandarin citrus fruit",
        "an orange fruit with textured pores on its rind",
    ],
    "potato": [
        "a photo of a raw brown potato tuber with earthy skin",
        "a close-up of potatoes with potato eyes or soil",
        "raw russet or golden potatoes",
    ],
    "banana": ["a photo of yellow, green, or spotted bananas", "a close-up of a banana fruit"],
    "onion": ["a photo of a red, yellow, or white onion bulb with papery skin", "whole raw onions"],
    "apple": ["a photo of a red, green, or yellow apple fruit", "a close-up of an apple"],
    "carrot": ["a photo of orange carrots", "raw carrot roots"],
    "cucumber": ["a photo of a green cucumber vegetable", "whole green cucumbers"],
    "bell-pepper": ["a photo of a green, red, or yellow bell pepper capsicum", "sweet bell pepper"],
    "eggplant": ["a photo of a purple eggplant brinjal aubergine", "glossy purple eggplants"],
    "okra": ["a photo of green okra ladyfinger bhindi pods", "fresh green okra"],
    "spinach": ["a photo of fresh or wilted green spinach leaves", "leafy green palak spinach"],
    "coriander": ["a photo of fresh green coriander cilantro herb leaves", "cilantro bunch"],
    "green-chilli": ["a photo of slender green chilli peppers", "fresh spicy green chillies"],
    "mango": ["a photo of a yellow, orange, or green mango fruit", "tropical mango"],
    "guava": ["a photo of a green or yellow guava fruit", "fresh guavas"],
    "papaya": ["a photo of a papaya fruit with yellow-green skin", "tropical papaya"],
    "lemon": ["a photo of a bright yellow lemon citrus fruit", "whole yellow lemons"],
    "lime": ["a photo of small green citrus limes", "fresh green limes"],
    "broccoli": ["a photo of a green broccoli head and florets", "fresh or yellowing broccoli"],
    "cauliflower": ["a photo of a white cauliflower head with green leaves", "cauliflower florets"],
    "cabbage": ["a photo of a green or purple cabbage head", "layered cabbage vegetable"],
    "garlic": ["a photo of white garlic bulbs or cloves", "raw garlic bulb"],
    "ginger": ["a photo of knobby brown ginger root", "fresh ginger rhizome"],
    "grapes": ["a photo of a bunch of green, red, or black grapes", "grape cluster"],
    "strawberry": ["a photo of red strawberries with green caps", "fresh or moldy strawberries"],
    "watermelon": ["a photo of a green striped watermelon or red slice", "watermelon fruit"],
    "avocado": ["a photo of a dark green or black avocado fruit", "whole or halved avocado"],
    "pomegranate": ["a photo of a red pomegranate fruit with crown", "deep red pomegranate"],
    "mushroom": ["a photo of white button or brown mushrooms", "culinary mushrooms"],
    "peas": ["a photo of green pea pods or shelled green peas", "fresh green peas"],
    "pumpkin": ["a photo of an orange or green pumpkin squash", "fresh pumpkin vegetable"],
}

CONDITION_PROMPTS = [
    ("clear", "No visible disease detected", "none", [
        "a photo of fresh, healthy, firm, unblemished produce with clean skin and no rot or mold",
        "a crisp, vibrant, disease-free fruit or vegetable in good condition",
    ]),
    ("disease", "Surface mold / fungal rot", "severe", [
        "a photo of rotten produce covered in fuzzy white, green, blue, or gray mold",
        "decaying fruit or vegetable with visible fungal mold growth",
    ]),
    ("disease", "Dark lesions / blight-like spots", "moderate", [
        "a photo of diseased produce with dark sunken lesions, blight, anthracnose, or bacterial spots",
        "fruit or vegetable with black or brown diseased patches and rot",
    ]),
    ("disorder", "Bruised / soft spots", "mild", [
        "a photo of bruised, dented, or slightly damaged produce with soft brown spots",
        "fruit or vegetable with minor surface bruising or scuffs",
    ]),
    ("disorder", "Wilted / yellowing / shriveled", "moderate", [
        "a photo of wilted, yellowed, wrinkled, or dehydrated produce",
        "shriveled or limp aging vegetables or leaves",
    ]),
]


@lru_cache(maxsize=1)
def _load_siglip():
    import torch
    from transformers import AutoModel, AutoProcessor

    try:
        model = AutoModel.from_pretrained(MODEL_ID, local_files_only=True)
        processor = AutoProcessor.from_pretrained(MODEL_ID, local_files_only=True)
    except OSError:
        model = AutoModel.from_pretrained(MODEL_ID)
        processor = AutoProcessor.from_pretrained(MODEL_ID)
    model.eval()

    produce_ids = list(PRODUCE_PROFILES.keys())
    produce_embs = []
    with torch.no_grad():
        for pid in produce_ids:
            inputs = processor(text=PRODUCE_PROMPTS[pid], return_tensors="pt", padding="max_length", truncation=True)
            feats = model.get_text_features(**inputs)
            if not isinstance(feats, torch.Tensor):
                feats = feats.pooler_output
            feats = feats / feats.norm(dim=-1, keepdim=True)
            mean_feat = feats.mean(dim=0)
            produce_embs.append(mean_feat / mean_feat.norm())
        produce_matrix = torch.stack(produce_embs, dim=0)

        cond_embs = []
        for _, _, _, prompts in CONDITION_PROMPTS:
            inputs = processor(text=prompts, return_tensors="pt", padding="max_length", truncation=True)
            feats = model.get_text_features(**inputs)
            if not isinstance(feats, torch.Tensor):
                feats = feats.pooler_output
            feats = feats / feats.norm(dim=-1, keepdim=True)
            mean_feat = feats.mean(dim=0)
            cond_embs.append(mean_feat / mean_feat.norm())
        cond_matrix = torch.stack(cond_embs, dim=0)

    return model, processor, produce_ids, produce_matrix, cond_matrix


def _softmax(scores: np.ndarray, temperature: float = 0.03) -> np.ndarray:
    scaled = (scores - scores.max()) / temperature
    exp = np.exp(np.clip(scaled, -40, 40))
    return exp / exp.sum()


def _surface_metrics(image: Image.Image) -> dict:
    arr = np.asarray(image.resize((224, 224)), dtype=np.float32) / 255.0
    center = arr[24:200, 24:200]
    gray = center @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    r, g, b = center[:, :, 0], center[:, :, 1], center[:, :, 2]
    dark_spot_ratio = float((gray < 0.16).mean())
    chroma = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    pale_fuzzy_ratio = float(((chroma < 0.09) & (gray > 0.58) & (gray < 0.92)).mean())
    return {"dark_spot_ratio": dark_spot_ratio, "pale_fuzzy_ratio": pale_fuzzy_ratio}


def analyze_with_siglip(image: Image.Image) -> dict:
    """Identify produce type and screen visible condition using SigLIP ViT-B/16."""
    import torch

    surface = _surface_metrics(image)
    with LOCK:
        model, processor, produce_ids, produce_matrix, cond_matrix = _load_siglip()
        inputs = processor(images=image, return_tensors="pt")
        with torch.no_grad():
            img_feat = model.get_image_features(**inputs)
            if not isinstance(img_feat, torch.Tensor):
                img_feat = img_feat.pooler_output
            img_feat = img_feat / img_feat.norm(dim=-1, keepdim=True)
            produce_sims = (img_feat @ produce_matrix.T).squeeze(0).cpu().numpy()
            cond_sims = (img_feat @ cond_matrix.T).squeeze(0).cpu().numpy()

    produce_probs = _softmax(produce_sims, temperature=0.03)
    ranked = np.argsort(-produce_probs)
    top_idx = int(ranked[0])
    crop_id = produce_ids[top_idx]
    crop_conf = float(produce_probs[top_idx])

    alternatives = [
        {"crop": produce_ids[int(i)], "name": PRODUCE_PROFILES[produce_ids[int(i)]][0], "score": round(float(produce_probs[int(i)]) * 100)}
        for i in ranked[1:4]
    ]

    cond_probs = _softmax(cond_sims, temperature=0.05)
    healthy_prob = float(cond_probs[0])
    issue_idx = int(np.argmax(cond_probs[1:])) + 1
    issue_prob = float(cond_probs[issue_idx])
    issue_state = CONDITION_PROMPTS[issue_idx][0]
    lesion_signal = surface["dark_spot_ratio"] > 0.34 and issue_prob > healthy_prob
    mold_signal = surface["pale_fuzzy_ratio"] > 0.28

    margin = issue_prob - healthy_prob
    strong_disease = issue_state == "disease" and ((margin >= 0.05 and issue_prob >= 0.25) or (lesion_signal and mold_signal))
    strong_disorder = issue_state == "disorder" and ((margin >= 0.09 and issue_prob >= 0.28) or lesion_signal)

    if not strong_disease and not strong_disorder:
        state = "clear"
        label = CONDITION_PROMPTS[0][1]
        severity = "none"
        score = round(min(98.0, max(62.0, (healthy_prob + 0.35) * 100)))
        freshness = round(min(98, max(76, 80 + healthy_prob * 22 - surface["dark_spot_ratio"] * 18)))
    else:
        state, label, severity, _ = CONDITION_PROMPTS[issue_idx]
        score = round(min(96.0, max(52.0, (issue_prob + 0.25) * 100)))
        penalty = {"mild": 24, "moderate": 44, "severe": 70}[severity]
        freshness = round(min(76, max(12, 88 - penalty - issue_prob * 18)))

    return {
        "crop": crop_id,
        "name": PRODUCE_PROFILES[crop_id][0],
        "confidence": round(crop_conf, 3),
        "alternatives": alternatives,
        "state": state,
        "label": label,
        "severity": severity,
        "score": score,
        "freshness": freshness,
    }
