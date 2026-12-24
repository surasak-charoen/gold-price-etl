import json
import logging
import os
import psycopg2

logger = logging.getLogger(__name__)


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5433"),
        dbname=os.getenv("DB_NAME", "gold_dw"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
    )


def load_to_postgres(raw_data: dict, clean_record: dict) -> None:
    """บันทึกทั้ง Raw Payload และ Clean Serving Table"""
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
        logger.info("Data loaded into PostgreSQL successfully.")
    finally:
        conn.close()