import torch, soundfile as sf
from diffusers import AudioLDM2Pipeline

_pipe = None

def bed(prompt, out_wav, seconds=6.0, seed=0):
    global _pipe
    if _pipe is None:
        _pipe = AudioLDM2Pipeline.from_pretrained(
            "cvssp/audioldm2", torch_dtype=torch.float16).to("cuda")
    g = torch.Generator("cuda").manual_seed(seed)
    a = _pipe(prompt, num_inference_steps=30, audio_length_in_s=seconds,
              generator=g).audios[0]
    sf.write(out_wav, a, 16000)
    return out_wav
