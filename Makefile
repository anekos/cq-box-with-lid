.PHONY: watch
watch:
	axe src/**/*.py -- uv run box-with-lid -- build --show

.PHONY: build
build:
	axe src/**/*.py -- uv run box-with-lid -- build

.PHONY: setup
setup:
	uv sync
	uv run pre-commit install
