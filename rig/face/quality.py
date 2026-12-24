import os, cv2, numpy as np

PROV = ["CUDAExecutionProvider", "CPUExecutionProvider"]
_app = None

def _fa():
    global _app
    if _app is None:
        from insightface.app import FaceAnalysis
        a = FaceAnalysis(name="buffalo_l", providers=PROV)
        a.prepare(ctx_id=0, det_size=(640, 640))
        _app = a
    return _app

def emb(img_path):
    f = _fa().get(cv2.imread(img_path))
    return f[0].normed_embedding if f else None

def similarity(a_path, b_path):
    a, b = emb(a_path), emb(b_path)
    if a is None or b is None:
        return 0.0
    return float(np.dot(a, b))

def sharpness(img_path):
    g = cv2.cvtColor(cv2.imread(img_path), cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())
