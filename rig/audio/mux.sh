#!/usr/bin/env bash
set -euo pipefail
ffmpeg -y -i "$1" -i "$2" -i "$3" \
  -filter_complex "[2:a]volume=0.35[amb];[1:a][amb]amix=inputs=2:duration=longest:dropout_transition=0[a]" \
  -map 0:v -map "[a]" -c:  -map 0:v -map "[a]" -c:  -map 0:v -map "[a]" -c:  -map 0:v -map "[a]" -c:  -map 0:v -map "[a]" -c:  -map 0:v -map "[a]" -c:  -map 0:v -map "[a]" -c:  -map 0:v -map "[a]" -c:  -map 0:v -map "[a
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           img = cv2.imread(target_img)
    tgt = fa.get(img)
    if not tgt:
        raise ValueError("no face in target")
    for f in tgt:
        img = sw.get(img, f, src[0], paste_back=True)
    cv2.imwrite(out_img, img)
    return out_img

def frames(src_face_img, in_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for n in sorted(os.listdir(in_dir)):
        if n.endswith(".png"):
            still(src_face_img, os.path.join(in_dir, n), os.path.join(out_dir, n))
    return out_dir
