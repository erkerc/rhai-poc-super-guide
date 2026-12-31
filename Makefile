PY ?= python3
.PHONY: help setup build gitops check test status index assets board serve package release-check

help:            ## Show the targets
	@grep -E '^[a-z-]+: *##' $(MAKEFILE_LIST) | sed -E 's/: *## */\t/' | expand -t18

setup:           ## Install the Python packages
	$(PY) -m pip install -r requirements.txt

build:           ## Build the site (one module: make build M=09-gpu-sharing)
	$(PY) tools/build.py $(M)

gitops:          ## Copy the guide manifests into gitops/submodules
	$(PY) tools/sync_gitops.py

check:           ## Run every check. Needs a full build first
	$(PY) tools/check.py

test:            ## Test the board with two temporary clones
	$(PY) tools/test_board.py

board:           ## Show the open tasks
	$(PY) tools/board.py list

assets:          ## Rewrite the picture galleries in wiki/assets
	$(PY) tools/assets.py gallery

status:          ## Show the verification status of each module
	$(PY) tools/release.py status

index:           ## Regenerate wiki/index.md
	$(PY) tools/wiki.py index

serve:           ## Serve site/ on http://localhost:8000
	$(PY) -m http.server 8000 -d site

package:         ## Create dist/rhai-poc-super-guide-<tag>.zip
	$(PY) tools/release.py package

release-check:   ## Fail unless the guide is ready to tag
	$(PY) tools/release.py gate
