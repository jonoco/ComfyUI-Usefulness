import torch


class ExtractImagePalette:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "color_limit": ("INT", {"default": 8, "min": 1, "max": 4096, "step": 1}),
            }
        }

    RETURN_TYPES = ("IMAGE", "STRING")
    RETURN_NAMES = ("palette_image", "hex_values")
    FUNCTION = "extract"
    CATEGORY = "image/analysis"
    TITLE = "Extract Image Palette"

    def extract(self, images, color_limit):
        # Quantize to 8-bit RGB so exact color counting is stable.
        pixels = (images.clamp(0.0, 1.0) * 255.0).round().to(torch.uint8)
        flat = pixels.reshape(-1, 3).to(torch.int32)

        packed = (flat[:, 0] << 16) | (flat[:, 1] << 8) | flat[:, 2]
        unique_colors, counts = torch.unique(packed, return_counts=True)

        top_n = min(color_limit, unique_colors.shape[0])
        order = torch.argsort(counts, descending=True)[:top_n]
        top_colors = unique_colors[order]

        r = ((top_colors >> 16) & 0xFF).to(torch.uint8)
        g = ((top_colors >> 8) & 0xFF).to(torch.uint8)
        b = (top_colors & 0xFF).to(torch.uint8)

        palette_rgb_u8 = torch.stack([r, g, b], dim=1)

        # Build an even-sized square RGBA palette. Unused cells are transparent.
        side = int(torch.ceil(torch.sqrt(torch.tensor(float(top_n)))).item())
        side = ((side + 1) // 2) * 2

        palette_rgba = torch.zeros((side * side, 4), dtype=torch.float32)
        palette_rgba[:top_n, :3] = palette_rgb_u8.to(torch.float32) / 255.0
        palette_rgba[:top_n, 3] = 1.0
        palette_image = palette_rgba.view(1, side, side, 4)

        rgb_values = palette_rgb_u8.tolist()
        hex_values = ", ".join(f"#{rv:02X}{gv:02X}{bv:02X}" for rv, gv, bv in rgb_values)

        return (palette_image, hex_values)
