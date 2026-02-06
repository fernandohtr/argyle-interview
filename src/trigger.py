"""Trigger script to start the book scraping pipeline."""

import logging

from tasks import discover_total_pages

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


def main() -> None:
    logger.info("=" * 60)
    logger.info("Starting Book Scraping Pipeline")
    logger.info("=" * 60)

    try:
        result = discover_total_pages.apply_async()

        logger.info("✓ Pipeline triggered successfully!")
        logger.info("  Task ID: %s", result.id)
        logger.info("  Monitor progress at: http://localhost:5555")
        logger.info("  Results will be written to: /output/books_data.json")
        logger.info("")
        logger.info("Waiting for task to complete...")

        ten_minutes = 600
        task_result = result.get(timeout=ten_minutes)

        logger.info("=" * 60)
        logger.info("Pipeline completed successfully!")
        logger.info("=" * 60)
        logger.info("Total pages: %s", task_result.get("total_pages"))
        logger.info("Workflow ID: %s", task_result.get("workflow_id"))

    except Exception:
        logger.exception("✗ Pipeline failed")


if __name__ == "__main__":
    main()
