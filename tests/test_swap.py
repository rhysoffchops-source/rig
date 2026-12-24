import numpy as np
from rig.face import swap

def test_mask_soft_edges():
    m = swap._mask((512, 512, 3), (200, 150, 300, 250))
    assert m.max() == 255
    assert m[200, 250] == 255
    assert m[0, 0] == 0
    assert 0 < m[150, 200] < 255

def test_match_noop_on_empty_mask():
    img = np.zeros((64, 64, 3), np.uint8)
    out = swap._match(img, img, np.zeros((64, 64), np.uint8))
    assert out.shape == img.shape
