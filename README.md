# Three-Level Asynchronous Book Scraping Pipeline

A containerized, production-grade web scraping system that efficiently extracts book data from books.toscrape.com using a three-level Celery task queue architecture.

## Architecture Overview

```
Level 1: Pagination Discovery
    ↓
Level 2: Page Scraping (Parallel)
    ↓
Level 3: Book Detail Extraction (Parallel)
    ↓
Aggregation & JSON Output
```

### How It Works

1. **Level 1** (`discover_total_pages`): Discovers total page count from homepage pagination
2. **Level 2** (`scrape_page`): Scrapes each catalogue page in parallel to extract book URLs (~20 books/page)
3. **Level 3** (`scrape_book_details`): Extracts detailed information from individual book pages
4. **Aggregation**: Collects all results, groups by category, and outputs structured JSON

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Make
- uv and python3.13 (for development)

### Build and Run

```bash
# Build and start all services
make up

# Verify services are running
docker compose ps

# Check logs
make logs
```

### Trigger the Scraping Pipeline

```bash
# Run the trigger script
make scrape
```

### Monitor Progress

- **Flower Dashboard**: http://localhost:5555

### View Results

```bash
# View the complete JSON output
cat output/books_data.json
```

## 📊 Output Structure

```json
{
  "scrape_metadata": {
    "timestamp": "2026-02-04T10:30:00Z",
    "duration_seconds": 45.3,
    "total_pages": 50,
    "total_books": 1000,
    "total_categories": 50,
    "failed_books": 0,
    "scraping_method": "pagination-based"
  },
  "categories": [
    {
      "name": "Travel",
      "book_count": 11,
      "books": [
        {
          "title": "It's Only the Himalayas",
          "url": "https://books.toscrape.com/catalogue/...",
          "upc": "a22124811bfa8350",
          "product_type": "Books",
          "price_advertised": 45.17,
          "price_excl_tax": 45.17,
          "price_incl_tax": 45.17,
          "tax": 0.00,
          "available": 19,
          "number_of_reviews": 0,
          "rating": 2,
          "description": "Wherever you go, whatever you do...",
          "image_url": "https://books.toscrape.com/media/...",
          "category": "Travel"
        }
      ]
    }
  ]
}
```

## 🛠️ Development

### Project Structure

```
argyle-interview/
├── src/
│   ├── __init__.py
│   ├── celery_app.py      # Celery configuration
│   ├── config.py          # Logging and configuration
│   ├── services.py        # Scraper service class
│   ├── tasks.py           # Three-level task hierarchy
│   ├── trigger.py         # Pipeline trigger script
│   ├── entities/          # Data models
│   └── tests/             # Unit tests
│       ├── conftest.py    # Pytest configuration
│       ├── test_scraping.py  # Scraper tests
│       └── fixtures/      # HTML test fixtures
├── output/                # JSON output directory (created automatically)
│   └── books_data.json    # Final aggregated results
├── docker-compose.yml     # Service orchestration
├── Dockerfile             # Worker container definition
├── pyproject.toml         # Python dependencies
└── README.md
```

### Make Commands

```bash
make up         # Start services
make down       # Stop services
make logs       # View logs
make scrape     # Trigger scraping pipeline
make clean      # Clean output and containers
make lint       # Run linting and type checking
make test       # Run unit tests
```

### Local Development

```bash
# Install dependencies
uv sync --all-groups
```

### Testing

The project includes comprehensive unit tests for all scraper methods.

```bash
# Run all tests
uv run pytest src/tests/ -v

# Run specific test class
uv run pytest src/tests/test_scraping.py::TestGetTitle -v

# Run with coverage report
uv run pytest src/tests/ --cov=src --cov-report=html

# Run tests inside Docker container
docker compose exec worker pytest src/tests/ -v
```

**Test Coverage:**
- Pagination discovery
- HTML parsing methods (title, price, rating, etc.)
- Book detail extraction
- Error handling and edge cases
- Result aggregation and JSON output

All tests use real HTML fixtures from books.toscrape.com to ensure accurate parsing.

## 🔧 Configuration

### Rate Limiting

- **Level 2 and 3 tasks**: 5 requests/second

Adjust in `src/config.py`:

```python
RATE_LIMIT = "5/s"
```

### Worker Concurrency

Modify in `docker-compose.yml`:

```yaml
command: celery -A src.celery_app worker --concurrency=8  # Increase concurrency
```

### Timeouts

Configure in `src/celery_app.py`:

```python
app.conf.update(
    task_time_limit=300,      # Hard limit (seconds)
    task_soft_time_limit=240  # Soft limit (seconds)
)
```

## 📈 Performance Characteristics

- **Typical Runtime**: 40-50 seconds for ~1000 books
- **Concurrency**: 4 parallel workers (configurable)
- **Rate Limiting**: Respectful to target site
- **Retry Logic**: 3 attempts with exponential backoff

### Reset Everything

```bash
make clean
make down
make up-build
```

## Technology Stack

- **Python 3.14**: Core language
- **Celery 5.6**: Task queue orchestration
- **Redis 7**: Message broker and result backend
- **httpx**: HTTP client for web requests
- **BeautifulSoup4**: HTML parsing
- **Flower 2.0**: Task monitoring dashboard
- **pytest**: Unit testing framework
- **Docker & Docker Compose**: Containerization

## Investigation Process

See [investigation.md](docs/investigation.md) for detailed investigation process.
