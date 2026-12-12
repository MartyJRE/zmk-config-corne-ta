# Regenerate the generated sources and the docs/ previews, serve the pixel
# editor, format the C code, and run the tests. Run `make` alone for the list of targets.

.PHONY: help assets gallery video editor format test
.DEFAULT_GOAL := help

EDITOR_PORT ?= 8000
# uv pins the tools: the generator's lockfile, this clang-format, and the
# test packages.
CLANG_FORMAT = uvx clang-format@23.1.5
PYTEST = uv run --no-project --python '>=3.11' --with pytest==9.2.0 --with playwright==1.65.3 --with pillow==13.0.0 pytest
EDITOR_URL = http://127.0.0.1:$(EDITOR_PORT)/tools/pixel_editor.html

# The text after `##` on a target line is its help.
help: ## Show this list
	@awk -F ':.*## ' '/^[a-z][a-z-]*:.*## / { printf "  make %-8s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

# The C of each theme in boards/shields/nice_view_themes/generated/<theme>/,
# and its previews in docs/themes/<theme>/.
assets: ## Generate the C assets and the docs/ previews of each theme
	uv run --locked tools/gen_assets.py

# The Gallery workflow runs both of these when a scene changes on master.
gallery: ## Draw the pictures of the main README from art/
	uv run --locked tools/gen_scenes.py --gallery

video: ## Make the video of the gallery in ../build/video/ (macOS, ffmpeg)
	uv run --locked tools/gen_video.py ../build/video/corne-fantasy-screens.mp4

# Chrome and Edge can save back to the file that you opened.
editor: ## Serve the repo on 127.0.0.1 and open the pixel editor (EDITOR_PORT=8000)
	@echo "Pixel editor: $(EDITOR_URL)"
	@echo "Stop it with Ctrl+C."
	@(sleep 1; python3 -m webbrowser -t "$(EDITOR_URL)" >/dev/null) &
	python3 -m http.server $(EDITOR_PORT) --bind 127.0.0.1 --directory .

# Generated files stay as written.
format: ## Format the C sources with clang-format
	find boards -name '*.[ch]' ! -path '*/generated/*' | xargs $(CLANG_FORMAT) -i

# The browser tests use Google Chrome. The tests write nothing into the repo.
test: ## Run the tests
	PYTHONDONTWRITEBYTECODE=1 $(PYTEST) -p no:cacheprovider tests
