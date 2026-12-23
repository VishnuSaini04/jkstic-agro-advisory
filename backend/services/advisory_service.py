import json
from pathlib import Path

from backend.config import PROJECT_ROOT

BASE = PROJECT_ROOT / "knowledgebase"
GUIDES = {
    "crop-advisory": BASE / "crops" / "crops.json",
    "irrigation-advisory": BASE / "irrigation" / "irrigation.json",
    "fertilizer-advisory": BASE / "fertilizers" / "fertilizers.json",
    "organic-farming": BASE / "organic_farming" / "organic_farming.json",
}


def _load_json(path: Path):
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def crops_index(guide: str = "crop-advisory"):
    """List the crops with records for this guide."""
    return sorted(_load_json(GUIDES[guide]))


CROP_ALIASES = {
    "bell pepper (capsicum)": "bell pepper",
    "capsicum": "bell pepper",
    "pepper, bell": "bell pepper",
    "sweet pepper": "bell pepper",
    "cherry (including sour)": "cherry",
    "corn": "maize",
    "corn (maize)": "maize",
    "grapes": "grape",
    "paddy": "rice",
    "soya bean": "soybean",
    "soyabean": "soybean",
    "summer squash": "squash",
    "sweet orange": "orange",
    "zucchini": "squash",
}


def guide_crop_key(crop: str) -> str:
    """Use one guide key for detector display names and common crop names."""
    name = " ".join(crop.lower().replace("_", " ").replace("-", " ").split())
    return CROP_ALIASES.get(name, name)


def _record(guide: str, crop: str):
    return _load_json(GUIDES[guide]).get(guide_crop_key(crop))


def crop_advisory(crop: str):
    record = _record("crop-advisory", crop)
    if not record:
        return None

    # Keep the original summary fields in sync with the detailed guides.
    return {
        **record,
        "irrigation_notes": (_record("irrigation-advisory", crop) or {}).get("general_guidance", ""),
        "fertilizer_notes": (_record("fertilizer-advisory", crop) or {}).get("general_nutrient_guidance", ""),
        "organic_farming_notes": (_record("organic-farming", crop) or {}).get("guidance", ""),
    }


def irrigation_advisory(crop: str):
    record = _record("irrigation-advisory", crop)
    if not record:
        return None
    details = _record("crop-advisory", crop) or {}
    return {**record, "jk_region_notes": details.get("jk_region_notes", "")}


def fertilizer_advisory(crop: str):
    return _record("fertilizer-advisory", crop)


def organic_advisory(crop: str):
    record = _record("organic-farming", crop)
    if not record:
        return None
    details = _record("crop-advisory", crop) or {}
    return {**record, "field_checks": details.get("field_checks", "")}


def equipment_info():
    return _load_json(BASE / "equipment" / "equipment.json")


def add_report_notes(cards: list[dict]) -> None:
    """Use general field practices, never unreviewed treatment or dose lists."""
    if not cards:
        return
    crops = _load_json(GUIDES["crop-advisory"])
    for card in cards:
        guide = crops.get(guide_crop_key(card["plant"]), {})
        card["field_practice"] = guide.get("pop_gap_notes")
