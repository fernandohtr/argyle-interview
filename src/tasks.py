from datetime import UTC, datetime
from typing import Any

from celery import chord, group

from celery_app import app
from config import RATE_LIMIT, logger
from services import Scraper

scraper = Scraper()


@app.task(bind=True, max_retries=3, default_retry_delay=60)
def discover_total_pages(self) -> dict[str, Any]:
    scraper.start_time = datetime.now(UTC)
    try:
        logger.info("Starting pagination discovery from homepage")

        total_pages = scraper.discover_total_pages()

        logger.info(f"Discovered {total_pages} total pages")

        page_tasks = group(
            scrape_page.s(page_num) for page_num in range(1, total_pages + 1)
        )

        workflow = chord(page_tasks)(aggregate_results.s())

    except Exception as exc:
        logger.exception("Failed to discover pages")
        raise self.retry(exc=exc) from exc

    else:
        return {
            "total_pages": total_pages,
            "workflow_id": workflow.id,
            "status": "spawned",
        }


@app.task(bind=True, max_retries=3, rate_limit=RATE_LIMIT, default_retry_delay=30)
def scrape_page(self, page_number: int) -> dict[str, Any]:
    try:
        logger.info(f"Scraping page {page_number}")

        book_results, valid_books = scraper.scrape_page(page_number)

        return {
            "page": page_number,
            "book_count": len(book_results),
            "books": valid_books,
            "failed_count": len(book_results) - len(valid_books),
        }

    except Exception as exc:
        logger.exception("Failed to scrape page {page_number}")
        raise self.retry(exc=exc) from exc


@app.task(bind=True, max_retries=3, rate_limit=RATE_LIMIT, default_retry_delay=20)
def scrape_book_details(self, book_url: str) -> dict[str, Any] | None:
    return scraper.scrape_book(book_url)


@app.task
def aggregate_results(page_results: list[dict[str, Any]]) -> dict[str, Any]:
    return scraper.aggregate_results(page_results)
