PY ?= python3

.PHONY: all analysis figures verify clean

all: analysis figures verify

analysis:            ## read data/raw/, write results/
	$(PY) scripts/run_analysis.py

figures: analysis    ## draw figures/ from results/
	$(PY) scripts/make_figures.py

verify: analysis     ## re-compute the headline numbers without the package
	$(PY) scripts/verify.py

clean:
	rm -rf results figures
