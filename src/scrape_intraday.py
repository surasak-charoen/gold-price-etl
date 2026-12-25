import logging
import re
from datetime import datetime
import requests
from bs4 import BeautifulSoup

from load import load_intraday_to_postgres, load_purity_to_postgres

logger = logging.getLogger(__name__)
URL = "https://xn--42cah7d0cxcvbbb9x.com/"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "th-TH,th;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://www.google.com/",
}

THAI_MONTHS = {
    "มกราคม": "01", "กุมภาพันธ์": "02", "มีนาคม": "03", "เมษายน": "04",
    "พฤษภาคม": "05", "มิถุนายน": "06", "กรกฎาคม": "07", "สิงหาคม": "08",
    "กันยายน": "09", "ตุลาคม": "10", "พฤศจิกายน": "11", "ธันวาคม": "12",
}


def _clean_number(text: str) -> float:
    cleaned = re.sub(r"[^0-9.\-]", "", text.replace(",", ""))
    return float(cleaned) if cleaned else 0.0


def _clean_nullable_number(text: str) -> float | None:
    """แปลงตัวเลข ถ้าเป็น n/a หรือค่าว่าง ให้คืนค่า None (NULL ใน DB)"""
    if not text or "n/a" in text.lower():
        return None
    cleaned = re.sub(r"[^0-9.\-]", "", text.replace(",", ""))
    return float(cleaned) if cleaned else None


def _fetch_soup() -> BeautifulSoup:
    """ดึง HTML จากหน้าเว็บ ทองคำราคา.com"""
    response = requests.get(URL, headers=HEADERS, timeout=15)
    response.raise_for_status()
    response.encoding = "utf-8"
    return BeautifulSoup(response.text, "lxml")                                               
                

def _extract_thai_date(soup: BeautifulSoup) -> str:
    """ดึงวันที่ภาษาไทยจากหัวตาราง เช่น 'ประจำวันที่ 24 ธันวาคม 2569' -> '2026-12-24'"""
    text = soup.get_text(" ", strip=True)
    match = re.search(r"(\d{1,2})\s+(" + "|".join(THAI_MONTHS.keys()) + r")\s+(\d{4})", text)
    if match:
        day, thai_month, thai_year = match.groups()
        ce_year = int(thai_year) - 543
        month = THAI_MONTHS[thai_month]
        return f"{ce_year}-{month}-{int(day):02d}"
    # fallback ใช้วันที่ปัจจุบันถ้าหาในหน้าเว็บไม่เจอ
    return datetime.now().strftime("%Y-%m-%d")


def scrape_intraday_table() -> list[dict]:
    """ดึงข้อมูลตารางราคาทองรายรอบ (9 คอลัมน์)"""
    soup = _fetch_soup()
    records = []

    for row in soup.find_all("tr"):
        tds = row.find_all("td")
        if len(tds) != 9:  # ตารางจริงมี 9 คอลัมน์
            continue

        cols = [td.get_text(" ", strip=True) for td in tds]
        dt_match = re.match(r"(\d{2})/(\d{2})/(\d{4})\s+(\d{2}:\d{2})", cols[0])
        if not dt_match:
            continue

        day, month, thai_year, time_str = dt_match.groups()
        ce_year = int(thai_year) - 543
        price_date = f"{ce_year}-{month}-{day}"
        update_time = f"{time_str}:00"

        # ตรวจสอบทิศทาง ขึ้น/ลง จาก HTML ของคอลัมน์ที่ 8 (index 8) หรือทั้งแถว
                            
        change_val = abs(_clean_number(cols[8]))
        row_html = str(tds[8]).lower() + " " + str(tds[0]).lower() + " " + str(row).lower()
        if "down" in row_html or "red" in row_html or "▼" in cols[8] or "-" in cols[8]:
            change_val = -change_val

        records.append(
            {
                "price_date": price_date,
                "update_time": update_time,
                "update_round": int(_clean_number(cols[1])),
                "gold_bar_buy": _clean_number(cols[2]),
                "gold_bar_sell": _clean_number(cols[3]),
                "gold_ornament_tax_base": _clean_number(cols[4]),
                "gold_ornament_sell": _clean_number(cols[5]),
                "gold_spot": _clean_number(cols[6]),
                "thb_exchange_rate": _clean_number(cols[7]),
                "price_change": change_val,
            }
        )

    return records


def scrape_purity_table() -> list[dict]:
    """ดึงข้อมูลตารางราคาทองตามความบริสุทธิ์ (4 คอลัมน์)"""
    soup = _fetch_soup()
    price_date = _extract_thai_date(soup)
    records = []

    for row in soup.find_all("tr"):
        tds = row.find_all("td")
        if len(tds) != 4:
            continue

        cols = [td.get_text(" ", strip=True) for td in tds]
        if not (cols[0].startswith("ทองคำแท่ง") or cols[0].startswith("ทองรูปพรรณ")):
            continue

        records.append(
            {
                "price_date": price_date,
                "gold_type": cols[0],
                "sell_per_baht": _clean_nullable_number(cols[1]),
                "buy_per_baht": _clean_nullable_number(cols[2]),
                "buy_per_gram": _clean_nullable_number(cols[3]),
            }
        )

    return records


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] - %(message)s")

    intraday_data = scrape_intraday_table()
    logger.info(f"Scraped {len(intraday_data)} intraday records.")
    if intraday_data:
        load_intraday_to_postgres(intraday_data)

    purity_data = scrape_purity_table()
    logger.info(f"Scraped {len(purity_data)} purity records.")
    if purity_data:
        load_purity_to_postgres(purity_data)