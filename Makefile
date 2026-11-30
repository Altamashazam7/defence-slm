.PHONY: setup extract clean dedup split build-task1 build-task2 contamination \
	baselines train eval quantise bench refusal demo test all-cpu

setup:
	uv sync

extract clean dedup split build-task1 build-task2 contamination baselines train eval \
quantise bench refusal demo all-cpu:
	@echo "Target '$@' is reserved and is not implemented. See README.md for supported commands."
	@exit 2

test:
	uv run pytest