def confidence_level(confidence: float, moderate: float = 0.70, high: float = 0.85) -> str:
    if confidence < moderate:
        return "Low"
    return "High" if confidence >= high else "Moderate"
