# Pakai Python dari .venv kalau ada, baik di Windows maupun Linux/macOS.
PYTHON ?= $(or $(wildcard .venv/Scripts/python.exe),$(wildcard .venv/bin/python),python3)

.PHONY: build test eval speed package demo

build:
	$(PYTHON) -m bakom_sans.build

test:
	$(PYTHON) -m pytest

eval:
	$(PYTHON) -m bakom_sans.evaluate

speed: build
	$(PYTHON) -m bakom_sans.speed

package:
	$(PYTHON) -m bakom_sans.package

demo: build
	$(PYTHON) -m http.server 8000 --bind 127.0.0.1 --directory demo
