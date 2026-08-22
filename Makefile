.PHONY: interactive
interactive:
	uv run box-with-lid -- interactive

.PHONY: build
build:
	axe src/**/*.py -- uv run box-with-lid -- build

.PHONY: watch
watch:
	axe src/**/*.py -- uv run box-with-lid -- build --show

.PHONY: setup
setup:
	uv sync
	uv run pre-commit install
