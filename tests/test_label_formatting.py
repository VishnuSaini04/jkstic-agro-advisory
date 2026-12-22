from ml.class_names import readable_label

def test_label_formatting():
    assert readable_label('Tomato___Late_blight') == 'Tomato - Late Blight'
