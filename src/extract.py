import logging
import time
import requests

API_URL = "https://api.chnwt.dev/thai-gold-api/latest"
logger = logging.getLogger(__name__)


def fetch_gold_price(max_retries: int = 3, delay_seconds: int = 5) -> dict:
    """ดึงข้อมูลราคาทองคำล่าสุดจาก Public API พร้อมระบบ Retry"""
    for attempt in range(1, max_retries + 1):
        try:
            logger.info(f"Extracting data from API (Attempt {attempt}/{max_retries})...")
            response = requests.get(API_URL, timeout=10)
            response.raise_for_status()
            data = response.json()
            logger.info("API extraction succeeded.")
            return data
        except requests.RequestException as e:
            logger.warning(f"Attempt {attempt} failed: {e}")
            if attempt < max_retries:
                time.sleep(delay_seconds)
            else:
                logger.error("Max retries reached. Extraction failed.")
                raise