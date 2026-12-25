import os
import shutil
import urllib.request
from pathlib import Path

from rig.app import app, image, vol, VOL, MOD

MODELS = [
    (
        "wan2.2_ti2v_5B_fp16.safetensors",
        "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/diffusion_models/wan2.2_ti2v_5B_fp16.safetensors",
        8_300_000_000,
    ),
    (
        "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
        "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors",
        5_600_000_000,
    ),
    (
        "wan2.2_vae.safetensors",
        "https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/vae/wan2.2_vae.safetensors",
        1_100_000_000,
    ),
]

@app.function(
    image=image,
    volumes={VOL: vol},
    timeout=21600,
    scaledown_window=60,
)
def install_wan_models():
    import time

    os.makedirs(MOD, exist_ok=True)
    free = shutil.disk_usage(MOD).free
    if free < 17_000_000_000:
        raise RuntimeError(
            f"Insufficient free volume space: {free:,} bytes. "
            "At least 17 GB is required."
        )

    results = []

    for filename, url, minimum in MODELS:
        destination = Path(MOD) / filename
        partial = Path(str(destination) + ".part")

        if destination.exists() and destination.stat().st_size >= minimum:
            size = destination.stat().st_size
            print(f"ALREADY INSTALLED: {filename} ({size:,} bytes)", flush=True)
            results.append((filename, size))
            continue

        print(f"DOWNLOADING: {filename}", flush=True)

        for attempt in range(1, 6):
            offset = partial.stat().st_size if partial.exists() else 0
            headers = {"User-Agent": "Playbun-Studio-Wan-Installer/1.0"}

            if offset:
                headers["Range"] = f"bytes={offset}-"

            request = urllib.request.Request(url, headers=headers)

            try:
                with urllib.request.urlopen(request, timeout=300) as response:
                    if offset and response.status != 206:
                        offset = 0
                    mode = "ab" if offset else "wb"
                    received = offset

                    with open(partial, mode) as output:
                        while True:
                            chunk = response.read(8 * 1024 * 1024)
                            if not chunk:
                                break
                            output.write(chunk)
                            received += len(chunk)

                            if received // 1_000_000_000 != (
                                received - len(chunk)
                            ) // 1_000_000_000:
                                print(
                                    f"{filename}: {received / 1e9:.2f} GB",
                                    flush=True,
                                )

                size = partial.stat().st_size
                if size < minimum:
                    raise RuntimeError(
                        f"Incomplete model: {filename}, "
                        f"{size:,} bytes; minimum {minimum:,}"
                    )

                os.replace(partial, destination)
                print(
                    f"INSTALLED: {filename} ({size:,} bytes)",
                    flush=True,
                )
                results.append((filename, size))
                break

            except Exception as error:
                print(
                    f"Attempt {attempt}/5 failed for {filename}: {error}",
                    flush=True,
                )
                if attempt == 5:
                    raise
                time.sleep(min(attempt * 5, 20))

    vol.commit()

    print("\nALL WAN MODEL FILES INSTALLED AND VOLUME COMMITTED")
    for filename, size in results:
        print(f"{filename}: {size:,} bytes")

    return {"installed": len(results), "models": results}


@app.local_entrypoint()
def main():
    result = install_wan_models.remote()
    print(result)
