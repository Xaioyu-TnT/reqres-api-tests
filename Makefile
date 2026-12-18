.PHONY: install test smoke report ui-install ui perf-install perf perf-public

install:
	python -m pip install -r requirements.txt

test:
	python -m pytest

smoke:
	python -m pytest -m smoke -q

report:
	python -m pytest --html=report.html --self-contained-html

ui-install:
	python -m pip install -r requirements-ui.txt

ui:
	python -m pytest ui -q --html=ui/report.html --self-contained-html

perf-install:
	python -m pip install -r requirements-perf.txt

perf:
	python perf/run_perf.py --target local --users 5 --spawn-rate 1 --run-time 20s --output-prefix perf/results/local-5u20s

perf-public:
	python perf/run_perf.py --target public --users 5 --spawn-rate 1 --run-time 20s --output-prefix perf/results/public-5u20s
