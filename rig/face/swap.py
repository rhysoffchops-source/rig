import os, cv2
from insightface.app import FaceAnalysis

_app = None

def _fa():
    global _app
    if _app is None:
        a = FaceAnalysis(name="buffalo_l", providers=["CUDAExecutionProvider"])
        a.prepare(ctx_id=0, det_size=(640, 640))
        _app = a
    return _app

def _swapper():
    from insightface.model_zoo import get_model
    m = get_model(os.environ.get("INSWAPPER", "/vol/models/inswapper_128.onnx"),
                  providers=["CUDAExecutionProvider"])
    m.prepare(ctx_id=0)
    return m

def still(src_face_img, target_img, out_img):
    fa, sw = _fa(), _swapper()
    src = fa.get(cv2.imread(src_face_img))
    if not src:
        raise ValueError("no face in source")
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
