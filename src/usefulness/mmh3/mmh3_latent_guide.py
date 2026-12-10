import node_helpers
from comfy_api.latest import io

class MiniMaxH3AddLatentGuide(io.ComfyNode):
    """Anchor image latent and/or audio latent guides at an arbitrary pixel frame of the target video."""

    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="MiniMaxH3AddLatentGuide",
            display_name="Add Guide for MiniMax H3",
            category="model/conditioning/minimax",
            description="Anchor an image, a short clip, audio, or a clip with its soundtrack at any frame of a MiniMax H3 video. Chain several nodes to anchor several frames.",
            inputs=[
                io.Conditioning.Input("positive"),
                io.Latent.Input("target_latent"),
                io.Latent.Input("image_latent", optional=True, tooltip="Image or video frames to anchor."),
                io.Latent.Input("audio_latent", optional=True,
                               tooltip="Soundtrack to anchor starting at the same frame index"),
                io.Int.Input("frame_idx", default=0, min=-9999, max=9999,
                             tooltip="Frame index to anchor the image or the clip's first frame at. Negative values are counted from the end of the video."),
            ],
            outputs=[io.Conditioning.Output(display_name="positive")],
        )

    @classmethod
    def execute(cls, positive, target_latent, frame_idx, image_latent=None, audio_latent=None) -> io.NodeOutput:
        samples = target_latent["samples"]
        if not samples.is_nested or len(samples.tensors) != 2 or samples.tensors[0].ndim != 5 or samples.tensors[0].shape[1] != 24:
            raise ValueError("MiniMaxH3AddLatentGuide expects a MiniMax H3 AV latent")
        if image_latent is None and audio_latent is None:
            raise ValueError("MiniMaxH3AddLatentGuide needs an image or an audio to anchor")

        keyframe = {"resolved_frame_index": frame_idx}
        if image_latent is not None:
            keyframe["latent"] = image_latent

        if audio_latent is not None:
            keyframe["audio_latent"] = audio_latent

        keyframes = list(positive[0][1].get("minimax_keyframes", []))
        keyframes.append(keyframe)
        positive = node_helpers.conditioning_set_values(positive, {"minimax_keyframes": keyframes})
        return io.NodeOutput(positive)
