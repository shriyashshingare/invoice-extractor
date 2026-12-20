.PHONY: install test lint run docker
install:
	pip install -e ".[dev]"
test:
	pytest -q
lint:
	ruff check src tests
run:
	uvicorn invoicex.api:app --reload
docker:
	docker build -t 06-invoice-extractor . && docker run -p 8000:8000 --env-file .env 06-invoice-extractor
