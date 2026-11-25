.PHONY: setup extract clean dedup split build-task1 build-task2 contamination \
	baselines train eval quantise bench refusal demo test all-cpu

setup:
	uv sync

extract clean dedup split build-task1 build-task2 contamination baselines train eval \
quantise bench refusal demo all-cpu:
	@echo "TODO: $@ is reserved for a later stage."

test:
	uv run pytest