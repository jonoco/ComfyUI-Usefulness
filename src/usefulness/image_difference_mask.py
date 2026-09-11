import torch
import numpy as np


class ImageDifferenceMask:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images_a": ("IMAGE",),
                "images_b": ("IMAGE",),
                "threshold": ("FLOAT", {"default": 0.05, "min": 0.0, "max": 1.0, "step": 0.001}),
                "sensitivity": ("FLOAT", {"default": 8.0, "min": 0.1, "max": 100.0, "step": 0.1}),
                "expand_radius": ("INT", {"default": 0, "min": 0, "max": 128, "step": 1}),
                "single_island": ("BOOLEAN", {"default": False}),
            }
        }

    RETURN_TYPES = ("MASK",)
    FUNCTION = "create_mask"
    CATEGORY = "mask"
    TITLE = "Image Difference Mask"

    def create_mask(self, images_a, images_b, threshold, sensitivity, expand_radius, single_island):
        images_b = self._match_batch_size(images_a, images_b)

        if images_a.shape[1:] != images_b.shape[1:]:
            raise ValueError("Both image inputs must have matching height, width, and channels")

        difference = torch.mean(torch.abs(images_a - images_b), dim=-1)
        mask = torch.clamp((difference - threshold) * sensitivity, min=0.0, max=1.0)
        mask = self._expand_mask(mask, expand_radius)
        if single_island:
            mask = self._keep_largest_island(mask)
        return (mask,)

    def _expand_mask(self, mask, radius):
        if radius <= 0:
            return mask

        kernel_size = radius * 2 + 1
        expanded = torch.nn.functional.max_pool2d(
            mask.unsqueeze(1), kernel_size=kernel_size, stride=1, padding=radius
        )
        return expanded.squeeze(1)

    def _keep_largest_island(self, mask):
        filtered = torch.zeros_like(mask)

        for i in range(mask.shape[0]):
            binary = (mask[i] > 0.0).detach().cpu().numpy()
            largest_component = self._largest_component(binary)
            if largest_component is None:
                continue

            component = torch.from_numpy(largest_component).to(device=mask.device, dtype=mask.dtype)
            filtered[i] = mask[i] * component

        return filtered

    def _largest_component(self, binary):
        height, width = binary.shape
        visited = np.zeros((height, width), dtype=np.bool_)
        largest = None
        largest_size = 0

        for y in range(height):
            for x in range(width):
                if not binary[y, x] or visited[y, x]:
                    continue

                stack = [(y, x)]
                visited[y, x] = True
                component_pixels = []

                while stack:
                    cy, cx = stack.pop()
                    component_pixels.append((cy, cx))

                    for ny in range(max(0, cy - 1), min(height, cy + 2)):
                        for nx in range(max(0, cx - 1), min(width, cx + 2)):
                            if visited[ny, nx] or not binary[ny, nx]:
                                continue
                            visited[ny, nx] = True
                            stack.append((ny, nx))

                component_size = len(component_pixels)
                if component_size > largest_size:
                    largest_size = component_size
                    largest = np.zeros((height, width), dtype=np.float32)
                    for py, px in component_pixels:
                        largest[py, px] = 1.0

        return largest

    def _match_batch_size(self, images_a, images_b):
        batch_size = images_a.shape[0]
        other_size = images_b.shape[0]

        if other_size == batch_size:
            return images_b

        if other_size < batch_size:
            last_img = images_b[-1].unsqueeze(0)
            repeat_count = batch_size - other_size
            return torch.cat([images_b, last_img.repeat(repeat_count, 1, 1, 1)], dim=0)

        return images_b[:batch_size]