import torch
import torch.nn.functional as F
import numpy as np
import cv2


class GradCAM:
    """
    Grad-CAM for EfficientNet-B2 from timm.
    Hooks into the last convolutional block to get feature maps
    and gradients, then produces a heatmap overlaid on the original image.
    """

    def __init__(self, model, target_layer_name="blocks.6"):
        self.model       = model
        self.activations = None
        self._capturing = False
        self._register_hooks(target_layer_name)

    def _register_hooks(self, layer_name):
        for name, module in self.model.named_modules():
            if name == layer_name:
                module.register_forward_hook(self._save_activation)
                print(f"GradCAM hooks registered on: {layer_name}")
                return
        print(f"WARNING: layer '{layer_name}' not found — GradCAM will not work.")

    def _save_activation(self, module, input, output):
        if self._capturing:
            # Start the graph here. Grad-CAM needs d(score)/d(features), never
            # d(score)/d(weights) or the layers before this feature map.
            self.activations = output.detach().requires_grad_(True)
            return self.activations

    @torch.enable_grad()
    def generate(self, input_tensor, class_idx=None):
        """
        Returns a heatmap numpy array (H, W) in range [0, 1].
        input_tensor: (1, C, H, W) on the correct device.
        """
        self.model.eval()
        self._capturing = True
        try:
            output = self.model(input_tensor.detach())
            if class_idx is None:
                class_idx = output.argmax(dim=1).item()
            features = self.activations
            if features is None:
                raise RuntimeError("Grad-CAM target layer was not reached")
            gradients, = torch.autograd.grad(output[0, class_idx], features)
        finally:
            self._capturing = False
            self.activations = None

        # Global average pool the gradients over spatial dims
        weights      = gradients.mean(dim=(2, 3), keepdim=True)  # (1, C, 1, 1)
        cam          = (weights * features.detach()).sum(dim=1).squeeze()  # (H, W)
        cam          = F.relu(cam)
        cam          = cam.cpu().numpy()

        # Normalise to [0, 1]
        cam_min, cam_max = cam.min(), cam.max()
        if cam_max - cam_min > 1e-8:
            cam = (cam - cam_min) / (cam_max - cam_min)
        else:
            cam = np.zeros_like(cam)

        return cam

    def overlay_on_image(self, original_img_rgb, cam, alpha=0.5):
        """
        Overlays the Grad-CAM heatmap on the original image.
        original_img_rgb : numpy (H, W, 3) uint8
        Returns          : numpy (H, W, 3) uint8
        """
        h, w        = original_img_rgb.shape[:2]
        cam_resized = cv2.resize(cam, (w, h))
        heatmap     = cv2.applyColorMap(np.uint8(255 * cam_resized), cv2.COLORMAP_JET)
        heatmap_rgb = cv2.cvtColor(heatmap, cv2.COLOR_BGR2RGB)
        overlay     = np.uint8(alpha * heatmap_rgb + (1 - alpha) * original_img_rgb)
        return overlay
