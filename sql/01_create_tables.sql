-- 1. Raw Layer: เก็บข้อมูลดิบจาก API
CREATE TABLE IF NOT EXISTS raw_gold_prices (
    id SERIAL PRIMARY KEY,
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    raw_payload JSONB NOT NULL
);

-- 2. Clean Serving Layer: เก็บข้อมูลที่ผ่านการแปลงและ Validation แล้ว
CREATE TABLE IF NOT EXISTS serving_gold_prices (
    price_date DATE NOT NULL,
    update_round INT NOT NULL,
    update_time VARCHAR(50),
    gold_bar_buy NUMERIC(12, 2) NOT NULL,
    gold_bar_sell NUMERIC(12, 2) NOT NULL,
    gold_ornament_buy NUMERIC(12, 2) NOT NULL,
    gold_ornament_sell NUMERIC(12, 2) NOT NULL,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (price_date, update_round)
);

CREATE TABLE IF NOT EXISTS gold_intraday_prices (
    -- วันและรอบการประกาศ
    price_date DATE NOT NULL,               -- วันที่ (ค.ศ.)
    update_time TIME NOT NULL,              -- เวลาที่ประกาศ เช่น 16:31:00
    update_round INT NOT NULL,              -- ครั้งที่ (1, 2, 3, ...)

    -- ทองคำแท่ง (บาท)
    gold_bar_buy NUMERIC(12, 2) NOT NULL,
    gold_bar_sell NUMERIC(12, 2) NOT NULL,

    -- ทองรูปพรรณ (บาท)
    gold_ornament_tax_base NUMERIC(12, 2) NOT NULL, -- ฐานภาษี
    gold_ornament_sell NUMERIC(12, 2) NOT NULL,     -- ขายออก

    -- ปัจจัยต่างประเทศ
    gold_spot NUMERIC(10, 2) NOT NULL,      -- ราคา Gold Spot (USD/oz)
    thb_exchange_rate NUMERIC(10, 4) NOT NULL, -- อัตราแลกเปลี่ยน (บาท/USD)

    -- การเปลี่ยนแปลง (บาท) เทียบกับรอบก่อนหน้า
    price_change NUMERIC(10, 2) NOT NULL,   -- บวก = ขึ้น (+50), ลบ = ลง (-100)

    -- Metadata
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- ป้องกันข้อมูลซ้ำในวันและรอบเดียวกัน
    PRIMARY KEY (price_date, update_round)
);

CREATE TABLE IF NOT EXISTS gold_purity_prices (
    price_date DATE NOT NULL,
    gold_type VARCHAR(50) NOT NULL,          -- เช่น 'ทองคำแท่ง 96.5%', 'ทองรูปพรรณ 90%'
    sell_per_baht NUMERIC(12, 2),            -- ราคาขาย/บาท (อนุญาต NULL สำหรับ n/a)
    buy_per_baht NUMERIC(12, 2),             -- ราคารับซื้อ/บาท
    buy_per_gram NUMERIC(12, 2),             -- ราคารับซื้อ/กรัม (อนุญาต NULL สำหรับ n/a)
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (price_date, gold_type)
);