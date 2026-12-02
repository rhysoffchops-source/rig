import pytest
from rig.persona import scene

@pytest.mark.skip(reason="requires Modal execution")
def test_ten_beats_hold_register():
    ...

def test_plan_shape():
    c = scene.card("rig/persona/card.json")
    p = scene.plan(c, n=10, seed=3)
    assert len(p) == 10 and p[0]["phase"] == "setup"
    assert all(b["dialogue"] for b in p)
