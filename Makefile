# Pakai Python dari .venv kalau ada, baik di Windows maupun Linux/macOS.
PYTHON ?= $(or $(wildcard .venv/Scripts/python.exe),$(wildcard .venv/bin/python),python3)

.PHONY: build test eval demo

build:
	$(PYTHON) -m bakom_sans.build

test:
	$(PYTHON) -m pytest

eval:
	$(error make eval baru tersedia di tahap 4, karena data uji belum ada)

demo:
	$(if $(wildcard demo/index.html),,$(error demo/index.html baru dibuat di tahap 3))
	$(PYTHON) -m http.server 8000 --bind 127.0.0.1 --directory demo
