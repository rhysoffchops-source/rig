import json
from pathlib import Path

WF = Path(__file__).parent / "workflows"


def load(name):
    return json.loads((WF / f"{name}.json").read_text())


def sub(wf, node, **inputs):
    wf[str(node)]["inputs"].update(inputs)
