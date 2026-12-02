BASE ?= lustify
.PHONY: deploy up down train video prune test
deploy:
	.venv/bin/modal deploy rig/api.py
	.venv/bin/modal deploy rig/cron.py
up:
	.venv/bin/modal serve rig/api.py
down:
	.venv/bin/modal app stop rig
train:
	.venv/bin/modal run rig/train.py --base $(BASE)
prune:
	.venv/bin/modal run rig/cron.py::prune
test:
	.venv/bin/pytest -q tests
