"""Unit tests for the cleaning and validation rules (no Odoo needed).  Run:  pytest migration/tests -q"""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rules as R  # noqa: E402


# ------------------------------------------------------------------ VAT
@pytest.mark.parametrize("raw", ["BE 0477.472.701", "0477472701", "be0477472701", "BE0477472701", "0477.472.701", "477472701"])
def test_be_vat_variants_normalise_to_odoo_format(raw):
    assert R.normalise_vat(raw) == "BE0477472701"


def test_be_check_digits_mod97():
    # 97 - (04774727 mod 97) = 1  -> '01'
    assert R.be_check_ok("0477472701")
    assert not R.be_check_ok("0477472702")


def test_be_vat_bad_checksum_rejected():
    with pytest.raises(R.RuleError) as e:
        R.normalise_vat("BE0477472702")
    assert e.value.rule == "vat_checksum"


def test_be_vat_must_start_with_0_or_1():
    with pytest.raises(R.RuleError) as e:
        R.normalise_vat("BE2477472701")
    assert e.value.rule == "vat_format"


def test_vat_missing_is_its_own_rule():
    with pytest.raises(R.RuleError) as e:
        R.normalise_vat(None)
    assert e.value.rule == "vat_missing"


def test_eu_vat_uses_country_prefix():
    assert R.normalise_vat("NL 004495445 B01") == "NL004495445B01"      # valid example number (python-stdnum docs)
    with pytest.raises(R.RuleError):
        R.normalise_vat("NL004495446B01")


def test_swiss_vat_formatted_like_odoo_expects():
    assert R.normalise_vat("CHE116281710MWST", "CH") == "CHE-116.281.710 MWST"


# ------------------------------------------------------------------ amounts
@pytest.mark.parametrize("raw,val", [("1.234,50", 1234.5), ("1,234.50", 1234.5), ("7,35", 7.35), ("7.35", 7.35), (12, 12.0), ("1 250,00", 1250.0)])
def test_amounts_eu_and_us(raw, val):
    assert R.parse_amount(raw) == pytest.approx(val)


@pytest.mark.parametrize("raw", ["1,234", "1.234"])
def test_ambiguous_amount_rejected(raw):
    with pytest.raises(R.RuleError) as e:
        R.parse_amount(raw)
    assert e.value.rule == "amount_ambiguous"


def test_column_locale_detects_dominant_style():
    assert R.column_locale(["1.234,50", "7,35", "2,10", "1,234.00"]) == "eu"


# ------------------------------------------------------------------ dates
@pytest.mark.parametrize("raw", ["31/12/2026", "2026-12-31", "31-12-26", "31.12.2026", date(2026, 12, 31), 46387])
def test_dates_mixed_formats(raw):
    assert R.parse_date(raw) == date(2026, 12, 31)


def test_bad_date_rejected():
    with pytest.raises(R.RuleError):
        R.parse_date("31st Dec")


# ------------------------------------------------------------------ units, tax, terms
@pytest.mark.parametrize("raw,uom", [("kg", "kg"), ("KG", "kg"), ("kilo", "kg"), ("1000 g", "kg"), ("pce", "unit"), ("Boîte", "box"), ("Sac 60 kg", "bag60")])
def test_uom_variants(raw, uom):
    assert R.map_uom(raw) == uom


def test_unknown_uom_rejected():
    with pytest.raises(R.RuleError) as e:
        R.map_uom("palette?")
    assert e.value.rule == "uom_unknown"


@pytest.mark.parametrize("raw,rate", [("6%", 6.0), ("21 %", 21.0), (0.06, 6.0), ("12", 12.0), ("0%", 0.0)])
def test_belgian_rates_accepted(raw, rate):
    assert R.parse_rate(raw) == rate


@pytest.mark.parametrize("raw", ["7%", "19%", "9%"])
def test_non_belgian_rates_rejected(raw):
    with pytest.raises(R.RuleError) as e:
        R.parse_rate(raw)
    assert e.value.rule == "tax_rate_not_be"


@pytest.mark.parametrize("raw,term", [("30 jours", "30"), ("30 j fin de mois", "30_eom"), ("Comptant", "immediate"), ("30 days", "30"), ("60 jours", "60")])
def test_payment_terms(raw, term):
    assert R.map_payment_term(raw) == term


def test_lead_time_weeks_and_months():
    assert R.lead_time_days("6 semaines") == 42
    assert R.lead_time_days("2 mois") == 60
    assert R.lead_time_days("21 jours") == 21


def test_invoice_total_rule():
    R.check_total(1000, 60, 1060, 6)
    with pytest.raises(R.RuleError) as e:
        R.check_total(420, 25.20, 455.20, 6)
    assert e.value.rule == "total_mismatch"


# ------------------------------------------------------------------ names (duplicate detection)
def test_name_key_ignores_accents_case_legal_form():
    assert R.name_key("Café du Sablon SRL") == R.name_key("CAFE DU SABLON")
    assert R.name_key("Green Beans Antwerp N.V.") == R.name_key("Green Beans Antwerp NV")


def test_title_case_only_fixes_all_upper_or_lower():
    assert R.title_case("CAFÉ DU PARC") == "Café du Parc"
    assert R.title_case("Café McCoffee") == "Café McCoffee"
