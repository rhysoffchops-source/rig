import modal
from rig.app import app, jobs
from rig.pipeline import run_job


@app.local_entrypoint()
def main():
    spec = {"kind": "stills", "card": "/vol/ref/card.json",
            "base": "lustify", "beats": 2, "seed": 11,
            "w": 1024, "h": 1024}
    run_job.remote("smk1", spec)
    print("JOB", jobs.get("smk1"))
