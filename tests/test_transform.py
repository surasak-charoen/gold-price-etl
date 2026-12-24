import pytest
from transform import validate_intraday_record


def test_validate_intraday_record_valid():
    sample = {
        "price_date": "2026-12-24",
        "update_round": 1,
        "gold_bar_buy": 58200.00,
        "gold_bar_sell": 58400.00,
        "thb_exchange_rate": 34.0600,
    }
    assert validate_intraday_record(sample) is True


def test_validate_intraday_record_bad_fx_rate():
    # จำลองเคสข้อมูลเพี้ยนรอบที่ 12 (ค่าเงินบาท = 4.0000)
    bad_sample = {
        "price_date": "2026-12-24",
        "update_round": 12,
        "gold_bar_buy": 58550.00,
        "gold_bar_sell": 58750.00,
        "thb_exchange_rate": 4.0000,
    }
    with pytest.raises(ValueError, match="Invalid thb_exchange_rate"):
        validate_intraday_record(bad_sample)


def test_validate_intraday_record_inverted_prices():
    bad_sample = {
        "price_date": "2026-12-24",
        "update_round": 2,
        "gold_bar_buy": 59000.00,  # รับซื้อสูงกว่าขายออก (ผิดปกติ)
        "gold_bar_sell": 58400.00,
        "thb_exchange_rate": 34.0600,
    }
    with pytest.raises(ValueError, match="Invalid gold bar prices"):
        validate_intraday_record(bad_sample)