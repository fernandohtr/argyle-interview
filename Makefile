up:
	docker compose up -d

up-build:
	docker compose up --build -d

down:
	docker compose down -v

logs:
	docker compose logs -f worker

scrape:
	@echo "Triggering book scraping pipeline..."
	docker compose exec worker python -m src.trigger

clean:
	rm -rf output/*.json
	docker compose down -v

lint:
	uv run ruff format . && uv run ruff check --fix . && uv run ty check .

test:
	PYTHONPATH=src uv run pytest -v
