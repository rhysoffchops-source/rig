import pytest, json, pathlib
from rig import cfg

@pytest.mark.skip(reason="requires Modal execution")
def test_seed_determinism():
    ...

def test_base_switch():
    assert cfg.base("pony")["prefix"].startswith("score_9")
    assert cfg.base("lustify")["prefix"] == ""
    assert cfg.base("pony")["cfg"] > cfg.base("lustify")["cfg"]

def test_detail_crop_inside_1024():
    wf = json.loads(pathlib.Path("rig/workflows/genital_detail.json").read_text())
    c = wf["5"]["inputs"]
    assert c["x"] + c["width"] <= 1024
    assert c["y"] + c["height"] <= 1024

def test_failures_has_six_rows():
    assert pathlib.Path("rig/detail/FAILURES.md").read_text().count("\n|") >= 7
