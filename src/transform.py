import logging
import re
from datetime import datetime

logger = logging.getLogger(__name__)


def _clean_price(value: str) -> float:
    """ลบลูกน้ำและแปลงข้อความเป็นตัวเลขทศนิยม"""
    cleaned = re.sub(r"[^0-9.]", "", str(value))
    return float(cleaned)


def _extract_round(update_time_text: str) -> int:
    """ดึงเลขครั้งที่ เช่น 'ครั้งที่ 1' -> 1"""
    match = re.search(r"ครั้งที่\s*(\d+)", update_time_text)
    return int(match.group(1)) if match else 1


def transform_and_validate(raw_data: dict) -> dict:
    """แปลงข้อมูลและทำ Data Validation"""
    if raw_data.get("status") != "success":
        raise ValueError(f"API status is not success: {raw_data.get('status')}")

    resp = raw_data["response"]
    price = resp["price"]

    record = {
        "price_date": datetime.now().strftime("%Y-%m-%d"),
        "update_round": _extract_round(resp.get("update_time", "")),
        "update_time": resp.get("update_time", ""),
        "gold_bar_buy": _clean_price(price["gold_bar"]["buy"]),
        "gold_bar_sell": _clean_price(price["gold_bar"]["sell"]),
        "gold_ornament_buy": _clean_price(price["gold"]["buy"]),
        "gold_ornament_sell": _clean_price(price["gold"]["sell"]),
    }

    # Validation Check 1: ราคาต้องมากกว่า 0
    for key in ["gold_bar_buy", "gold_bar_sell", "gold_ornament_buy", "gold_ornament_sell"]:
        if record[key] is None or record[key] <= 0:
            raise ValueError(f"Validation failed: {key} must be > 0 (got {record[key]})")

    # Validation Check 2: ราคาขายออกต้อง >= ราคารับซื้อ
    if record["gold_bar_sell"] < record["gold_bar_buy"]:
        raise ValueError(
            f"Validation failed: gold_bar_sell ({record['gold_bar_sell']}) < buy ({record['gold_bar_buy']})"
        )

    logger.info(f"Validation passed: {record}")
    return record

def validate_intraday_record(record: dict) -> bool:
    """ตรวจสอบคุณภาพข้อมูลเบื้องต้น (Data Quality Rule)"""
    # ค่าเงินบาท THB/USD โดยทั่วไปควรอยู่ในช่วง 25.00 - 45.00
    fx = record.get("thb_exchange_rate", 0)
    if not (25.0 <= fx <= 45.0):
        raise ValueError(f"Invalid thb_exchange_rate detected: {fx}")

    # ราคาทองคำแท่งรับซื้อต้องมากกว่า 0 และน้อยกว่าราคาขายออก
    if record["gold_bar_buy"] <= 0 or record["gold_bar_buy"] > record["gold_bar_sell"]:
        raise ValueError(
            f"Invalid gold bar prices: buy={record['gold_bar_buy']}, sell={record['gold_bar_sell']}"
        )

    return True