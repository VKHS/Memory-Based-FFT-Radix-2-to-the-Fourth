# make sim        all Verilog machines on the same samples, bit by bit (Icarus Verilog, less than a minute)
# make wave       the same, and build/fft256.vcd for a waveform viewer: gtkwave tb/word-42.gtkw
# make lint       strict check of the Verilog code (Verilator)
# make synth      resources of every machine, tb/synthesis.csv (Yosys, about ten minutes)
# make vectors    tb/samples.hex and tb/results.hex
# make figures    all figures and films
# make test       all tests
PY    ?= python3
PIPE  ?= 0
SHELF ?= 0
GAPS  ?= 0
TOPS   = fft256_r16_flow_graph fft256_r16_pipeline fft256_r16_pipeline_mdc fft256_r16_memory \
         fft256_r24_flow_graph fft256_r24_pipeline fft256_r24_memory fft256_r24_memory_1
RTL    = $(shell grep '^rtl/' tb/files.f)

.PHONY: sim wave lint synth vectors figures test

sim:
	@mkdir -p build
	iverilog -g2005 -Wall -Ptb_fft256.PIPE=$(PIPE) -Ptb_fft256.SHELF=$(SHELF) -Ptb_fft256.GAPS=$(GAPS) -s tb_fft256 -o build/sim.vvp -f tb/files.f
	vvp -n build/sim.vvp

wave:
	@mkdir -p build
	iverilog -g2005 -Wall -DWAVE -s tb_fft256 -o build/wave.vvp -f tb/files.f
	vvp -n build/wave.vvp

lint:
	@for top in $(TOPS); do for pipe in 0 3; do \
	  verilator --lint-only -Wall -Wno-UNUSEDSIGNAL --unroll-count 256 -GPIPE=$$pipe --top-module $$top $(RTL) && echo "$$top PIPE=$$pipe clean" || exit 1; done; done

synth:
	$(PY) tb/synthesize.py

vectors:
	$(PY) -m models.fixed_point

figures:
	$(PY) -m drawing.build

test:
	$(PY) -m pytest tests
