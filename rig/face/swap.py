import os, cv2, subprocess, tempfile
import numpy as np

MODEL = os.environ.get("INSWAPPER", "/vol/models/inswapper_128.onnx")
ROOT = os.environ.get("INSIGHT_ROOT", "/vol/models/insightface")
PROV = ["CUDAExecutionProvider", "CPUExecutionProvider"]
_app = None

def _fa():
    global _app
    if _app is None:
        from insightface.app import FaceAnalysis
        a = FaceAnalysis(name="buffalo_l", root=ROOT, providers=PROV)
        a.prepare(ctx_id=0, det_size=(640, 640))
        _app = a
    return _app

def _swapper():
    from insightface.model_zoo import get_model
    return get_model(MODEL, providers=PROV)

def _mask(shape, bbox, pad=0.35, feather=0.35):
    h, w = shape[:2]
    x1, y1, x2, y2 = [int(v) for v in bbox]
    bw, bh = max(1, x2 - x1), max(1, y2 - y1)
    cx, cy = x1 + bw // 2, y1 + bh // 2
    m = np.zeros((h, w), np.uint8)
    cv2.ellipse(m, (cx, cy), (int(bw * (0.5 + pad)), int(bh * (0.5 + pad))), 0, 0, 360, 255, -1)
    k = max(3, int(min(bw, bh) * feather) | 1)
    return cv2.GaussianBlur(m, (k, k), 0)

def _match(face_bgr, target_bgr, mask):
    m = mask > 32
    if m.sum() < 200:
        return face_bgr
    a = cv2.cvtColor(face_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    b = cv2.cvtColor(target_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    for c in range(3):
        am, asd = a[..., c][m].mean(), a[..., c][m].std() + 1e-6
        bm, bsd = b[..., c][m].mean(), b[..., c][m].std() + 1e-6
        a[..., c] = (a[..., c] - am) * (bsd / asd) + bm
    return cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)

def _sharpen(img, mask, amount=0.9):
    soft = cv2.GaussianBlur(img, (0, 0), 1.2)
    sharp = cv2.addWeighted(img, 1.0 + amount, soft, -amount, 0)
    a = (mask.astype(np.float32) / 255.0)[..., None]
    return (sharp.astype(np.float32) * a + img.astype(np.float32) * (1 - a)).astype(np.uint8)

_enh = None
def _enhancer():
    global _enh
    if _enh is None:
        import onnxruntime as ort
        _enh = ort.InferenceSession("/vol/models/gpen_bfr_512.onnx", providers=PROV)
    return _enh

def _enhance_face(img, f):
    h, w = img.shape[:2]
    x1, y1, x2, y2 = [int(v) for v in f.bbox]
    pad = int(max(x2 - x1, y2 - y1) * 0.35)
    x1, y1 = max(0, x1 - pad), max(0, y1 - pad)
    x2, y2 = min(w, x2 + pad), min(h, y2 + pad)
    crop = img[y1:y2, x1:x2]
    if crop.size == 0:
        return img
    sq = cv2.resize(crop, (512, 512), interpolation=cv2.INTER_LANCZOS4)
    blob = sq[:, :, ::-1].astype(np.float32) / 255.0
    blob = ((blob - 0.5) / 0.5).transpose(2, 0, 1)[None]
    sess = _enhancer()
    out = sess.run(None, {sess.get_inputs()[0].name: blob})[0][0]
    out = np.clip(np.transpose(out, (1, 2, 0))[:, :, ::-1] * 255, 0, 255).astype(np.uint8)
    out = cv2.resize(out, (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_AREA)
    m = np.zeros(crop.shape[:2], np.float32)
    cv2.ellipse(m, (crop.shape[1] // 2, crop.shape[0] // 2),
                (int(crop.shape[1] * 0.42), int(crop.shape[0] * 0.46)), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), max(3, crop.shape[1] * 0.06))[..., None]
    img[y1:y2, x1:x2] = (out.astype(np.float32) * m + crop.astype(np.float32) * (1 - m)).astype(np.uint8)
    return img

MODEL_SS = os.environ.get("SIMSWAP", "/vol/models/simswap_unofficial_512.onnx")
_ss = None
def _ssess():
    global _ss
    if _ss is None:
        import onnxruntime as ort
        _ss = ort.InferenceSession(MODEL_SS, providers=PROV)
    return _ss

def _blob(bgr):
    return (bgr[:, :, ::-1].astype(np.float32) / 255.0).transpose(2, 0, 1)[None]

def still512(src_face_img, target_img, out_img, weight=1.0, boost=3.0, enhance=True):
    from insightface.utils import face_align
    fa = _fa()
    src = fa.get(cv2.imread(src_face_img))
    if not src:
        raise ValueError("no face in source")
    img = cv2.imread(target_img)
    if img is None:
        raise ValueError("cannot decode target")
    h0, w0 = img.shape[:2]
    if boost and boost > 1.0:
        img = cv2.resize(img, (int(w0 * boost), int(h0 * boost)), interpolation=cv2.INTER_LANCZOS4)
    faces = fa.get(img)
    if not faces:
        raise ValueError("no face in target")
    sid = src[0].embedding.astype(np.float32)[None]
    sess = _ssess()
    for f in faces:
        M = face_align.estimate_norm(f.kps, 512)
        crop = cv2.warpAffine(img, M, (512, 512), borderMode=cv2.BORDER_REPLICATE)
        out = sess.run(None, {"target": _blob(crop), "source": sid})[0][0]
        out = np.clip(np.transpose(out, (1, 2, 0))[:, :, ::-1] * 255, 0, 255).astype(np.uint8)
        warped = cv2.warpAffine(out, cv2.invertAffineTransform(M),
                                (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REPLICATE)
        m = _mask(img.shape, f.bbox, 0.05, 0.30)
        cand = _match(warped, img, m)
        a = (m.astype(np.float32) / 255.0)[..., None] * weight
        img = (cand.astype(np.float32) * a + img.astype(np.float32) * (1 - a)).astype(np.uint8)
    if enhance:
        for f in fa.get(img):
            img = _enhance_face(img, f)
    if boost and boost > 1.0:
        img = cv2.resize(img, (w0, h0), interpolation=cv2.INTER_AREA)
    cv2.imwrite(out_img, img)
    return out_img

_enh = None
def _enhancer():
    global _enh
    if _enh is None:
        import onnxruntime as ort
        _enh = ort.InferenceSession("/vol/models/gpen_bfr_512.onnx", providers=PROV)
    return _enh

def _enhance_face(img, f):
    h, w = img.shape[:2]
    x1, y1, x2, y2 = [int(v) for v in f.bbox]
    pad = int(max(x2 - x1, y2 - y1) * 0.35)
    x1, y1 = max(0, x1 - pad), max(0, y1 - pad)
    x2, y2 = min(w, x2 + pad), min(h, y2 + pad)
    crop = img[y1:y2, x1:x2]
    if crop.size == 0:
        return img
    sq = cv2.resize(crop, (512, 512), interpolation=cv2.INTER_LANCZOS4)
    blob = sq[:, :, ::-1].astype(np.float32) / 255.0
    blob = ((blob - 0.5) / 0.5).transpose(2, 0, 1)[None]
    sess = _enhancer()
    out = sess.run(None, {sess.get_inputs()[0].name: blob})[0][0]
    out = np.clip(np.transpose(out, (1, 2, 0))[:, :, ::-1] * 255, 0, 255).astype(np.uint8)
    out = cv2.resize(out, (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_AREA)
    m = np.zeros(crop.shape[:2], np.float32)
    cv2.ellipse(m, (crop.shape[1] // 2, crop.shape[0] // 2),
                (int(crop.shape[1] * 0.42), int(crop.shape[0] * 0.46)), 0, 0, 360, 1.0, -1)
    m = cv2.GaussianBlur(m, (0, 0), max(3, crop.shape[1] * 0.06))[..., None]
    img[y1:y2, x1:x2] = (out.astype(np.float32) * m + crop.astype(np.float32) * (1 - m)).astype(np.uint8)
    return img

MODEL_SS = os.environ.get("SIMSWAP", "/vol/models/simswap_unofficial_512.onnx")
_ss = None
def _ssess():
    global _ss
    if _ss is None:
        import onnxruntime as ort
        _ss = ort.InferenceSession(MODEL_SS, providers=PROV)
    return _ss

def _blob(bgr):
    return (bgr[:, :, ::-1].astype(np.float32) / 255.0).transpose(2, 0, 1)[None]

def still512(src_face_img, target_img, out_img, weight=1.0, boost=3.0, enhance=True):
    from insightface.utils import face_align
    fa = _fa()
    src = fa.get(cv2.imread(src_face_img))
    if not src:
        raise ValueError("no face in source")
    img = cv2.imread(target_img)
    if img is None:
        raise ValueError("cannot decode target")
    h0, w0 = img.shape[:2]
    if boost and boost > 1.0:
        img = cv2.resize(img, (int(w0 * boost), int(h0 * boost)), interpolation=cv2.INTER_LANCZOS4)
    faces = fa.get(img)
    if not faces:
        raise ValueError("no face in target")
    sid = src[0].embedding.astype(np.float32)[None]
    sess = _ssess()
    for f in faces:
        M = face_align.estimate_norm(f.kps, 512)
        crop = cv2.warpAffine(img, M, (512, 512), borderMode=cv2.BORDER_REPLICATE)
        out = sess.run(None, {"target": _blob(crop), "source": sid})[0][0]
        out = np.clip(np.transpose(out, (1, 2, 0))[:, :, ::-1] * 255, 0, 255).astype(np.uint8)
        warped = cv2.warpAffine(out, cv2.invertAffineTransform(M),
                                (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REPLICATE)
        m = _mask(img.shape, f.bbox, 0.05, 0.30)
        cand = _match(warped, img, m)
        a = (m.astype(np.float32) / 255.0)[..., None] * weight
        img = (cand.astype(np.float32) * a + img.astype(np.float32) * (1 - a)).astype(np.uint8)
    if enhance:
        for f in fa.get(img):
            img = _enhance_face(img, f)
    if boost and boost > 1.0:
        img = cv2.resize(img, (w0, h0), interpolation=cv2.INTER_AREA)
    cv2.imwrite(out_img, img)
    return out_img

def still(src_face_img, target_img, out_img, weight=0.92, boost=2.0, sharpen=0.9, enhance=True):
    fa, sw = _fa(), _swapper()
    src = fa.get(cv2.imread(src_face_img))
    if not src:
        raise ValueError("no face in source")
    img = cv2.imread(target_img)
    if img is None:
        raise ValueError("cannot decode target: %d bytes" % os.path.getsize(target_img))
    h0, w0 = img.shape[:2]
    if boost and boost > 1.0:
        img = cv2.resize(img, (int(w0 * boost), int(h0 * boost)), interpolation=cv2.INTER_LANCZOS4)
    faces = fa.get(img)
    if not faces:
        raise ValueError("no face in target")
    s = src[0]
    for f in faces:
        cand = sw.get(img.copy(), f, s, paste_back=True)
        m = _mask(img.shape, f.bbox, 0.05, 0.30)
        cand = _match(cand, img, m)
        if sharpen:
            cand = _sharpen(cand, m, sharpen)
        alpha = (m.astype(np.float32) / 255.0)[..., None] * weight
        img = (cand.astype(np.float32) * alpha + img.astype(np.float32) * (1 - alpha)).astype(np.uint8)
    if enhance:
        for f in fa.get(img):
            img = _enhance_face(img, f)
    if enhance:
        for f in fa.get(img):
            img = _enhance_face(img, f)
    if boost and boost > 1.0:
        img = cv2.resize(img, (w0, h0), interpolation=cv2.INTER_AREA)
    cv2.imwrite(out_img, img)
    return out_img

def frames(src_face_img, in_dir, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for n in sorted(os.listdir(in_dir)):
        if os.path.splitext(n)[1].lower() in (".png", ".jpg", ".jpeg"):
            still(src_face_img, os.path.join(in_dir, n), os.path.join(out_dir, n))
    return out_dir

def video(src_face_img, in_mp4, out_mp4, fps=16, weight=0.92):
    d = tempfile.mkdtemp()
    fd, od = os.path.join(d, "f"), os.path.join(d, "o")
    os.makedirs(fd)
    os.makedirs(od)
    subprocess.run(["ffmpeg", "-y", "-i", in_mp4, "-vsync", "0", os.path.join(fd, "%06d.png")], check=True, capture_output=True)
    for n in sorted(os.listdir(fd)):
        still(src_face_img, os.path.join(fd, n), os.path.join(od, n), weight=weight, boost=1.5)
    subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-i", os.path.join(od, "%06d.png"), "-i", in_mp4,
                    "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", out_mp4], check=True, capture_output=True)
    return out_mp4
