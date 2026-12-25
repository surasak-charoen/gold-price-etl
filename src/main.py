import logging
from pathlib import Path
from dotenv import load_dotenv

from extract import fetch_gold_price
from transform import transform_and_validate
from load import (
    load_to_postgres,
    load_intraday_to_postgres,
    load_purity_to_postgres,
)
from scrape_intraday import scrape_intraday_table, scrape_purity_table
from notify import send_discord_alert  # <-- 1. เพิ่มบรรทัดนี้
import logging
import time
from datetime import datetime
from zoneinfo import ZoneInfo

# ตั้งให้ logging ใช้เวลาไทย (UTC+7)
def bangkok_time(*args):
    return datetime.now(ZoneInfo("Asia/Bangkok")).timetuple()

logging.Formatter.converter = bangkok_time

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
    summary = []  # เก็บสรุปผลแต่ละงานไว้ส่งทีเดียว

    # 1. Pipeline จาก Public API (ราคารอบล่าสุด)
    try:
        logger.info("--- [1/3] Running API ETL ---")
        raw_data = fetch_gold_price()
        clean_record = transform_and_validate(raw_data)
        load_to_postgres(raw_data, clean_record)
        logger.info("API ETL finished successfully.")
        summary.append(
            f"✅ **API ETL**: สำเร็จ (ทองแท่งรับซื้อ {clean_record['gold_bar_buy']:,.0f} / ขายออก {clean_record['gold_bar_sell']:,.0f})"
        )
    except Exception as e:
        logger.exception(f"API ETL failed: {e}")
        summary.append(f"❌ **API ETL Failed**: {e}")

    # 2. Pipeline จาก Web Scraping (ตารางรายรอบทั้งวัน)
    try:
        logger.info("--- [2/3] Running Intraday Scrape ETL ---")
        intraday_records = scrape_intraday_table()
        logger.info(f"Scraped {len(intraday_records)} intraday records.")
        if intraday_records:
            load_intraday_to_postgres(intraday_records)
        logger.info("Intraday Scrape ETL finished successfully.")
        summary.append(f"✅ **Intraday Scrape**: สำเร็จ ({len(intraday_records)} แถว)")
    except Exception as e:
        logger.exception(f"Intraday Scrape ETL failed: {e}")
        summary.append(f"❌ **Intraday Scrape Failed**: {e}")

    # 3. Pipeline จาก Web Scraping (ตารางราคาทองตามความบริสุทธิ์)
    try:
        logger.info("--- [3/3] Running Purity Scrape ETL ---")
        purity_records = scrape_purity_table()
        logger.info(f"Scraped {len(purity_records)} purity records.")
        if purity_records:
            load_purity_to_postgres(purity_records)
        logger.info("Purity Scrape ETL finished successfully.")
        summary.append(f"✅ **Purity Scrape**: สำเร็จ ({len(purity_records)} แถว)")
    except Exception as e:
        logger.exception(f"Purity Scrape ETL failed: {e}")
        summary.append(f"❌ **Purity Scrape Failed**: {e}")

    # 2. ส่งสรุปผลเข้า Discord ทีเดียวเมื่อรันจบ
    message = "**📊 สรุปผล Gold Price ETL Pipeline**\n" + "\n".join(summary)
    send_discord_alert(message)

    logger.info("=== Pipeline Finished ===")


if __name__ == "__main__":
    run_pipeline()