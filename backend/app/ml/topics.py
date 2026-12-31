"""Small offline topic recommender. No complaint text leaves the API."""

import json
import re
from functools import lru_cache
from hashlib import blake2s
from pathlib import Path

import numpy as np

MODEL = Path(__file__).with_name("topics.json")


def features(text):
    return set(re.findall(r"[a-z]{3,}", text.lower()))


def buckets(text):
    return sorted(
        {
            int.from_bytes(blake2s(word.encode(), digest_size=2).digest(), "little")
            for word in features(text)
        }
    )


@lru_cache(maxsize=1)
def load():
    return json.loads(MODEL.read_text())


def suggest(text):
    found = set()
    # High-specificity terms help with short descriptions with sparse context.
    anchors = {
        "road_damage": {"pothole", "potholes", "asphalt"},
        "garbage": {"garbage", "rubbish", "trash", "litter"},
        "waterlogging": {"waterlogging", "waterlogged", "flooded", "flooding"},
        "open_drain": {"manhole", "manholes"},
    }
    local_terms = {
        "street_light": (
            "street light",
            "streetlight",
            "सड़क की बत्ती",
            "स्ट्रीट लाइट",
            "వీధి దీప",
            "వీధిలైట్",
        ),
        "water_supply": (
            "water leak",
            "water supply",
            "पानी की आपूर्ति",
            "पानी का रिसाव",
            "నీటి సరఫరా",
            "నీటి లీక్",
        ),
        "drainage": ("blocked drain", "sewage", "नाली बंद", "मलजल", "మురుగు"),
        "damaged_property": ("broken bench", "damaged bus stop", "टूटी बेंच", "విరిగిన బెంచ్"),
        "road_damage": (
            "road damage",
            "broken road",
            "गड्ढ",
            "सड़क टूटी",
            "റോഡിൽ കുഴി",
            "గుంతలు",
            "ಗುಂಡಿ",
        ),
        "garbage": ("कचरा", "कूड़ा", "മാലിന്യ", "ചവറ്", "చెత్త", "ಕಸ"),
        "waterlogging": ("जलभराव", "पानी भरा", "വെള്ളക്കെട്ട്", "నీరు నిలిచ", "ನೀರು ನಿಂತ"),
        "open_drain": ("मैनहोल", "खुला नाला", "മാൻഹോൾ", "మ్యాన్‌హోల్", "ಮ್ಯಾನ್ಹೋಲ್"),
    }
    found.update(
        code for code, terms in local_terms.items() if any(t in text.lower() for t in terms)
    )
    words = features(text)
    found.update(code for code, terms in anchors.items() if words & terms)
    # Historical models are restricted to offline evaluation until field validation.
    return sorted(found)


def experimental_topics(text):
    from app.config import get_settings
    from app.ml.indic import predict

    found = set(suggest(text))
    found.update(predict(text, get_settings().indic_dir))
    model = load()
    for clause in re.split(r"[.!?;,\n]|\b(?:and|also|plus)\b", text, flags=re.I)[:16]:
        vectors = [model["weights"][str(w)] for w in buckets(clause) if str(w) in model["weights"]]
        if not vectors:
            continue
        scores = np.sum(vectors, axis=0) / np.sqrt(len(vectors)) + model["bias"]
        probs = np.exp(scores - scores.max())
        top = int(scores.argmax())
        if top < 4 and probs[top] / probs.sum() >= model["threshold"][top]:
            found.add(model["labels"][top])
    return sorted(found)
