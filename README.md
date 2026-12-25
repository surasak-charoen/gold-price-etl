# Gold Price ETL Pipeline (`gold-price-etl`)

![CI Status](https://github.com/surasak-charoen/gold-price-etl/actions/workflows/ci.yml/badge.svg)

End-to-End ETL Pipeline สำหรับดึงข้อมูลราคาทองคำไทยแบบอัตโนมัติจากหลายแหล่ง (**Public REST API** และ **Web Scraping**) นำมาแปลงรูปแบบ ตรวจสอบความถูกต้อง และบันทึกลง **PostgreSQL** (รันผ่าน Docker) พร้อมรองรับการรันซ้ำแบบ Idempotent และเก็บ Log การทำงานครบทุกขั้นตอน

---

## Architecture & Data Flow

```mermaid
flowchart LR
    A[Public REST API\napi.chnwt.dev] -->|extract.py| B[transform.py\nClean & Validate]
    C[ทองคำราคา.com\nHTML Tables] -->|scrape_intraday.py\nBeautifulSoup + lxml| D[(PostgreSQL\ngold_dw)]
    B -->|load.py\nload_to_postgres| D

    subgraph PostgreSQL Tables
        D --> T1[raw_gold_prices]
        D --> T2[serving_gold_prices]
        D --> T3[gold_intraday_prices]
        D --> T4[gold_purity_prices]
    end