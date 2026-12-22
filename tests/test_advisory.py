from ml.disease_advisory import advisory_for_label

def test_advisory_structure():
    out = advisory_for_label('Tomato___Late_blight')
    assert 'crop' in out and 'disclaimer' in out
