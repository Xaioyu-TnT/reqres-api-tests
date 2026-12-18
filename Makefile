.PHONY: install test smoke report

install:
	python -m pip install -r requirements.txt

test:
	python -m pytest

smoke:
	python -m pytest -m smoke -q

report:
	python -m pytest --html=report.html --self-contained-html
