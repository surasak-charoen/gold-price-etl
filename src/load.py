import json
import logging
import os
import psycopg2
from psycopg2.extras import execute_values

logger = logging.getLogger(__name__)

def get_db_connection():
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return psycopg2.connect(database_url)
    
    # สำรองไว้ใช้กับ Docker บนเครื่องตัวเอง
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5433"),
        dbname=os.getenv("DB_NAME", "gold_dw"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
    )    


def load_to_postgres(raw_data: dict, clean_record: dict) -> None:
    """บันทึกทั้ง Raw Payload และ Clean Serving Table (สำหรับข้อมูลรอบล่าสุดจาก API)"""
    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                # 1. Insert ลง Raw Table
                cur.execute(
                    "INSERT INTO raw_gold_prices (raw_payload) VALUES (%s)",
                    (json.dumps(raw_data, ensure_ascii=False),),
                )

                # 2. Insert ลง Serving Table (ถ้าซ้ำวันที่+ครั้งที่ ให้ข้าม)
                cur.execute(
                    """
                    INSERT INTO serving_gold_prices (
                        price_date, update_round, update_time,
                        gold_bar_buy, gold_bar_sell,
                        gold_ornament_buy, gold_ornament_sell
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (price_date, update_round) DO NOTHING;
                    """,
                    (
                        clean_record["price_date"],
                        clean_record["update_round"],
                        clean_record["update_time"],
                        clean_record["gold_bar_buy"],
                        clean_record["gold_bar_sell"],
                        clean_record["gold_ornament_buy"],
                        clean_record["gold_ornament_sell"],
                    ),
                )
        logger.info("Data loaded into raw_gold_prices and serving_gold_prices successfully.")
    finally:
        conn.close()


def load_intraday_to_postgres(intraday_records: list[dict]) -> None:
    """บันทึกข้อมูลราคาทองคำรายรอบ (หลายแถว) ลงตาราง gold_intraday_prices"""
    if not intraday_records:
        logger.warning("No intraday records to load.")
        return

    query = """
        INSERT INTO gold_intraday_prices (
            price_date, update_time, update_round,
            gold_bar_buy, gold_bar_sell,
            gold_ornament_tax_base, gold_ornament_sell,
            gold_spot, thb_exchange_rate, price_change
        ) VALUES %s
        ON CONFLICT (price_date, update_round) DO NOTHING;
    """

    # แปลง List of Dict ให้เป็น List of Tuple ตามลำดับคอลัมน์
    values = [
        (
            r["price_date"],
            r["update_time"],
            r["update_round"],
            r["gold_bar_buy"],
            r["gold_bar_sell"],
            r["gold_ornament_tax_base"],
            r["gold_ornament_sell"],
            r["gold_spot"],
            r["thb_exchange_rate"],
            r["price_change"],
        )
        for r in intraday_records
    ]

    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                execute_values(cur, query, values)
        logger.info(f"Loaded {len(values)} intraday records into gold_intraday_prices successfully.")
    finally:
        conn.close()


def load_purity_to_postgres(purity_records: list[dict]) -> None:
    """บันทึกข้อมูลราคาทองตามความบริสุทธิ์ลงตาราง gold_purity_prices"""
    if not purity_records:
        logger.warning("No purity records to load.")
        return

    query = """
        INSERT INTO gold_purity_prices (
            price_date, gold_type, sell_per_baht, buy_per_baht, buy_per_gram
        ) VALUES %s
        ON CONFLICT (price_date, gold_type) DO UPDATE SET
            sell_per_baht = EXCLUDED.sell_per_baht,
            buy_per_baht  = EXCLUDED.buy_per_baht,
            buy_per_gram  = EXCLUDED.buy_per_gram,
            ingested_at   = CURRENT_TIMESTAMP;
    """

    values = [
        (
            r["price_date"],
            r["gold_type"],
            r["sell_per_baht"],
            r["buy_per_baht"],
            r["buy_per_gram"],
        )
        for r in purity_records
    ]

    conn = get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                execute_values(cur, query, values)
        logger.info(f"Loaded {len(values)} purity records into gold_purity_prices successfully.")
    finally:
        conn.close()