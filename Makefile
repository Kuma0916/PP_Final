CXX ?= g++
NVCC ?= nvcc
CXXFLAGS ?= -O3 -std=c++17 -Wall -Wextra -Wpedantic -fopenmp
NVCCFLAGS ?= -O3 -std=c++17 -lineinfo -Xcompiler=-fopenmp -gencode arch=compute_120,code=sm_120
INCLUDES := -Iinclude
MODEL := src/model.cpp src/track.cpp
BUILD := build
LATEXMK ?= latexmk
PYTHON ?= python3

.PHONY: all cpu cuda repair experiments test test-cuda test-resident test-smooth clean paper report proposal slides figure figures figures-all reproduce-check documents-check submission-check final-analysis gpu-analysis gpu-check extension-analysis extension-check final-check release

all: cpu

cpu: $(BUILD)/racing_ga

cuda: $(BUILD)/racing_ga_cuda

repair: $(BUILD)/repair

experiments: $(BUILD)/racing_experiments_cuda

$(BUILD)/racing_experiments_cuda: src/experiments.cpp $(MODEL) src/cuda_evaluator.cu include/racing/evolution.hpp include/racing/cuda_evaluator.hpp include/racing/model.hpp | $(BUILD)
	$(NVCC) $(NVCCFLAGS) $(INCLUDES) src/experiments.cpp $(MODEL) src/cuda_evaluator.cu -o $@

$(BUILD)/repair: src/repair.cpp $(MODEL) include/racing/model.hpp | $(BUILD)
	$(CXX) $(CXXFLAGS) $(INCLUDES) src/repair.cpp $(MODEL) -o $@

$(BUILD):
	mkdir -p $(BUILD)

$(BUILD)/racing_ga: src/main.cpp $(MODEL) src/cuda_stub.cpp include/racing/model.hpp include/racing/cuda_evaluator.hpp include/racing/evolution.hpp | $(BUILD)
	$(CXX) $(CXXFLAGS) $(INCLUDES) src/main.cpp $(MODEL) src/cuda_stub.cpp -o $@

$(BUILD)/racing_ga_cuda: src/main.cpp $(MODEL) src/cuda_evaluator.cu include/racing/model.hpp include/racing/cuda_evaluator.hpp include/racing/evolution.hpp | $(BUILD)
	$(NVCC) $(NVCCFLAGS) $(INCLUDES) src/main.cpp $(MODEL) src/cuda_evaluator.cu -o $@

test: $(BUILD)/racing_ga
	./$(BUILD)/racing_ga --self-test --backend cpu
	$(CXX) $(CXXFLAGS) $(INCLUDES) tests/model_test.cpp $(MODEL) -o $(BUILD)/model_test
	OMP_NUM_THREADS=24 ./$(BUILD)/model_test
	$(CXX) $(CXXFLAGS) $(INCLUDES) tests/public_model_test.cpp $(MODEL) -o $(BUILD)/public_model_test
	./$(BUILD)/public_model_test

test-cuda: $(BUILD)/racing_ga_cuda
	./$(BUILD)/racing_ga_cuda --self-test --backend cuda

test-resident: cuda
	$(NVCC) $(NVCCFLAGS) $(INCLUDES) tests/resident_test.cpp $(MODEL) src/cuda_evaluator.cu -o $(BUILD)/resident_test
	./$(BUILD)/resident_test

test-smooth: cpu
	$(CXX) $(CXXFLAGS) $(INCLUDES) tests/smooth_model_test.cpp $(MODEL) -o $(BUILD)/smooth_model_test
	./$(BUILD)/smooth_model_test

clean:
	rm -f $(BUILD)/racing_ga $(BUILD)/racing_ga_cuda

final-analysis:
	$(PYTHON) scripts/analyze_final.py

gpu-analysis:
	$(PYTHON) scripts/analyze_gpu_focus.py

gpu-check: cpu repair
	$(PYTHON) tests/verify_gpu_focus.py

extension-analysis: cpu repair
	$(PYTHON) -m evaluation.run

# Rebuild the seven current report figures using committed measurements.
# CPU programs only re-evaluate saved paths; these targets need no CUDA/GPU.
figures: extension-analysis

figure: cpu repair
	$(PYTHON) -m evaluation.run --figure "$(FIG)"

# Regenerate the retained proposal/historical plots, then restore current
# report figures and table macros last.
figures-all: cpu repair
	$(PYTHON) -m evaluation.run --all

reproduce-check:
	$(PYTHON) scripts/check_reproduction.py

extension-check:
	$(PYTHON) tests/verify_extension.py
	$(PYTHON) tests/verify_smooth.py

report:
	$(LATEXMK) -pdf -synctex=1 -interaction=nonstopmode -halt-on-error -cd paper/final.tex

paper: report

proposal:
	$(LATEXMK) -pdf -synctex=1 -interaction=nonstopmode -halt-on-error -cd paper/proposal/proposal.tex

slides:
	$(LATEXMK) -pdf -synctex=1 -interaction=nonstopmode -halt-on-error -cd slides/presentation.tex

documents-check: report slides
	$(PYTHON) scripts/check_documents.py

submission-check: report slides
	$(PYTHON) scripts/check_documents.py --submission

final-check: cpu cuda repair test test-cuda
	$(PYTHON) tests/final_checks.py
	$(PYTHON) tests/verify_delivery.py

release:
	$(PYTHON) scripts/package_final.py
