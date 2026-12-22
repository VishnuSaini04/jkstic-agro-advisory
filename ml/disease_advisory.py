from ml.class_names import readable_label


def advisory_for_label(label: str, *, uncertain: bool = False, multiple_matches: bool = False) -> dict:
    parts = readable_label(label).split(" - ")
    crop = parts[0] if parts else "Unknown Crop"
    condition = parts[1] if len(parts) > 1 else "Uncertain condition"
    advisory = {
        "crop": crop,
        "condition": condition,
        "description": "AI-assisted visual screening suggests this condition. Symptom overlap is possible.",
        "preliminary_action": "Isolate severely affected plants and capture clearer multi-angle photos.",
        "prevention": "Follow sanitation, crop rotation, and recommended Package of Practices.",
        "when_to_consult_expert": "Consult agriculture/horticulture officers when symptoms spread quickly or confidence is low.",
        "disclaimer": "Do not apply pesticides blindly. Consult local agriculture/horticulture experts for confirmed treatment.",
    }
    if uncertain or multiple_matches:
        advisory.update(
            condition="Uncertain condition" if uncertain else "Multiple possible matches",
            description=(
                "The best match is below the confidence threshold."
                if uncertain else "Overlapping regions produced different labels. A single photo cannot confirm multiple diseases."
            ),
            preliminary_action="Retake the photo with one leaf in focus and good lighting.",
            prevention="Wait for confirmation before choosing a treatment.",
            when_to_consult_expert="Ask a local agricultural expert to verify the symptoms before acting.",
        )
    elif condition.lower() == "healthy":
        advisory.update(
            description="The closest match is a healthy leaf. Other conditions may still be present.",
            preliminary_action="Monitor the plant for new or persistent symptoms.",
        )
    return advisory
