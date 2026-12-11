DAFNY ?= dafny
PYTHON ?= ../.venv/bin/python

.PHONY: verify verify-patterns verify-examples verify-wrong render-examples test test-patterns test-examples test-transpiler all clean

verify: verify-patterns verify-examples verify-wrong

verify-patterns:
	$(PYTHON) run_optimization_templates.py

verify-examples:
	$(PYTHON) toy_harness.py run-all

verify-wrong:
	$(PYTHON) toy_harness.py run-wrong-all

render-examples:
	$(PYTHON) toy_harness.py render-all

test:
	$(PYTHON) -m unittest discover -s tests -v

test-patterns:
	$(PYTHON) -m unittest tests.test_optimization_templates -v

test-examples:
	$(PYTHON) -m unittest tests.test_toy_harness -v

test-transpiler:
	$(PYTHON) -m unittest tests.test_transpiler -v

all: verify test

clean:
	rm -rf generated/examples __pycache__ examples/__pycache__ tests/__pycache__ .hypothesis
