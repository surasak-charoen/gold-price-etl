import pytest
from bs4 import BeautifulSoup
from scrape_intraday import (
    _clean_number,
    _clean_nullable_number,
    _extract_thai_date,
)


class TestNumberCleaning:
    def test_clean_number_standard(self):
        assert _clean_number("58,450.00") == 58450.0
        assert _clean_number("3,652.00") == 3652.0
        assert _clean_number("17") == 17.0

    def test_clean_number_empty_or_invalid(self):
        assert _clean_number("") == 0.0
        assert _clean_number("   ") == 0.0

    def test_clean_nullable_number_na(self):
        assert _clean_nullable_number("n/a") is None
        assert _clean_nullable_number("N/A") is None
        assert _clean_nullable_number("") is None

    def test_clean_nullable_number_valid(self):
        assert _clean_nullable_number("59,351.85") == 59351.85
        assert _clean_nullable_number("3,778.00") == 3778.0


class TestThaiDateExtraction:
    def test_extract_thai_date_december(self):
        html = "<div>ราคาทองทุกชนิดตามประกาศสมาคมค้าทองคำ ประจำวันที่ 24 ธันวาคม 2569</div>"
        soup = BeautifulSoup(html, "lxml")
        assert _extract_thai_date(soup) == "2026-12-24"

    def test_extract_thai_date_single_digit_day(self):
        html = "<div>ประจำวันที่ 5 มกราคม 2570</div>"
        soup = BeautifulSoup(html, "lxml")
        assert _extract_thai_date(soup) == "2027-01-05"