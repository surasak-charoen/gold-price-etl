import logging
from pathlib import Path
from dotenv import load_dotenv

from extract import fetch_gold_price
from transform import transform_and_validate
from load import load_to_postgres

load_dotenv()

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "pipeline.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger(__name__)


def run_pipeline():
    logger.info("=== Starting Gold Price ETL Pipeline ===")
    try:
        raw_data = fetch_gold_price()
        clean_record = transform_and_validate(raw_data)
        load_to_postgres(raw_data, clean_record)
        logger.info("=== Pipeline Finished Successfully ===")
    except Exception as e:
        logger.exception(f"Pipeline failed: {e}")


if __name__ == "__main__":
    run_pipeline()