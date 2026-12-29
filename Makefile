.PHONY: install lint test playground eval tf-plan

install:
	uv sync --all-extras

lint:
	uv run ruff check app/ tests/

test:
	uv run pytest -v tests/

playground:
	uv run agents-cli playground

eval:
	uv run pytest -v tests/test_eval_harness.py
	uv run agents-cli eval generate --dataset tests/eval_dataset.json && uv run agents-cli eval grade --config tests/eval_config.yaml

tf-plan:
	cd deployment/terraform && terraform init && terraform plan
