The Docker build copies only `best_model.pth` and `leaf_gate.pth` from this folder.
Keep both inference checkpoints in sync with the classifier labels and model loader.
Confirm redistribution rights before publishing weights or container images.
Other checkpoints and ONNX exports remain ignored.
