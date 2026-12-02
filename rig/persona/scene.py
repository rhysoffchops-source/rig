import json, pathlib, random

BEATS = ["setup", "beat", "escalation", "afterglow"]

def card(path):
    return json.loads(pathlib.Path(path).read_text())

def plan(c, n=8, seed=0):
    r = random.Random(seed)
    out = []
    for i in range(n):
        phase = BEATS[min(len(BEATS) - 1, i * len(BEATS) // max(1, n))]
        out.append({
            "i": i, "phase": phase,
            "shot": r.choice(["medium", "close", "wide", "over-shoulder"]),
            "camera": r.choice(["locked", "slow push", "handheld drift"]),
            "wardrobe": "on" if phase == "setup" else ("partial" if phase == "beat" else "off"),
            "pose": r.choice(["kneeling", "seated", "standing", "reclined"]),
            "expression": r.choice(["direct", "half-lidded", "laughing", "caught"]),
            "dialogue": line(c, phase, i),
        })
    return out

def line(c, phase, i):
    tic = c["tics"][i % len(c["tics"])]
    if phase == "setup":
        return f"{tic}. Come here."
    if phase == "beat":
        return f"{tic}. Slower."
    if phase == "escalation":
        return "Look at me. Don't stop."
    return f"{tic}. Stay."

def prompt(c, beat):
    return (f"{c['build']}, {beat['shot']} shot, {beat['pose']}, "
            f"wardrobe {beat['wardrobe']}, {beat['expression']} expression, "
            f"{c['register']}")
