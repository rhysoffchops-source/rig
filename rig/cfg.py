BASES = {
    "lustify": {"ckpt": "lustifySDXL.safetensors", "prefix": "", "cfg": 5.0},
    "pony": {"ckpt": "ponyDiffusionV6XL.safetensors",
             "prefix": "score_9, score_8_up, score_7_up, ", "cfg": 7.0},
    "biglust": {"ckpt": "bigLust.safetensors", "prefix": "", "cfg": 5.5},
    "flux": {"ckpt": "fluxNSFW-fp8.safetensors", "prefix": "", "cfg": 3.5},
    "chroma": {"ckpt": "Chroma1-HD-fp8mixed.safetensors", "prefix": "", "cfg": 4.0},
}

def base(name):
    if name not in BASES:
        raise ValueError(f"unknown base {name}")
    return BASES[name]
