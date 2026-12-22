import json
from pathlib import Path
from typing import List


def load_class_names(path: Path) -> List[str]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        # The training notebook saved label -> index. Preserve the model's output order.
        if all(type(index) is int for index in data.values()):
            if sorted(data.values()) != list(range(len(data))):
                raise ValueError(f"Expected unique consecutive class indices in {path}")
            data = sorted(data, key=data.__getitem__)
        elif set(data) == {str(i) for i in range(len(data))}:
            data = [data[str(i)] for i in range(len(data))]
    if not isinstance(data, list) or not data or not all(isinstance(s, str) and s.strip() for s in data):
        raise ValueError(f"Invalid class labels in {path}")
    return data


def readable_label(raw: str) -> str:
    cleaned = raw.replace("___", " - ").replace("__", " - ").replace("_", " ")
    return " ".join(w.capitalize() for w in cleaned.split())
