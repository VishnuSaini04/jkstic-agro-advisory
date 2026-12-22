import torch

from ml.confidence import confidence_level
from ml.predict import summarize_prediction

def test_confidence_levels():
    assert confidence_level(0.9) == 'High'
    assert confidence_level(0.75) == 'Moderate'
    assert confidence_level(0.2) == 'Low'


def test_ranking_and_advice_use_configured_thresholds():
    scores = torch.tensor([.75, .125, .125])
    classes = ["Cashew__healthy", "Cashew__red_rust", "Cashew__gumosis"]
    healthy = summarize_prediction(scores, classes, low_threshold=.75, high_threshold=.75)
    assert healthy["confidence_level"] == "High" and not healthy["uncertain"]
    assert [entry["class"] for entry in healthy["top_3"]] == classes
    assert "Monitor" in healthy["advisory"]["preliminary_action"]
    uncertain = summarize_prediction(scores, classes, low_threshold=.80)
    assert uncertain["confidence_level"] == "Low" and uncertain["uncertain"]
    assert "Retake" in uncertain["advisory"]["preliminary_action"]
