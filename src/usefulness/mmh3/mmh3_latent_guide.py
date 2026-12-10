import node_helpers

class MiniMaxH3AddLatentGuide:
    """Anchor image latent and/or audio latent guides at an arbitrary pixel frame of the target video."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "positive": ("CONDITIONING",),
                "target_latent": ("LATENT",),
                "frame_idx": ("INT", {"default": 0, "min": -99999, "max": 99999, "step": 1}),
            },
            "optional": {
                "image_latent": ("LATENT",),
                "audio_latent": ("LATENT",),
            }
        }

    CATEGORY = "usefulness"
    RETURN_TYPES = ("CONDITIONING",)
    FUNCTION = "execute"
    TITLE = "MiniMax H3 Add Latent Guide"

    def execute(self, positive, target_latent, frame_idx, image_latent=None, audio_latent=None):
        image_latent_copy = image_latent.copy() if image_latent is not None else None
        audio_latent_copy = audio_latent.copy() if audio_latent is not None else None
        samples = target_latent["samples"]
        if not samples.is_nested or len(samples.tensors) != 2 or samples.tensors[0].ndim != 5 or samples.tensors[0].shape[1] != 24:
            raise ValueError("MiniMaxH3AddLatentGuide expects a MiniMax H3 AV latent")
        if image_latent is None and audio_latent is None:
            raise ValueError("MiniMaxH3AddLatentGuide needs an image or an audio to anchor")

        keyframe = {"resolved_frame_index": frame_idx}
        if image_latent_copy is not None:
            keyframe["latent"] = image_latent_copy["samples"]

        if audio_latent_copy is not None:
            keyframe["audio_latent"] = audio_latent_copy["samples"]

        keyframes = list(positive[0][1].get("minimax_keyframes", []))
        keyframes.append(keyframe)
        positive = node_helpers.conditioning_set_values(positive, {"minimax_keyframes": keyframes})
        return (positive,)
