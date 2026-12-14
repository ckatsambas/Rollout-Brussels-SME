"""Pure cleaning and validation rules (no Odoo, no I/O) so they are easy to unit-test.

Every function either returns a cleaned value or raises RuleError(rule, suggested_fix).
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime, timedelta

# ---------------------------------------------------------------- errors
class RuleError(ValueError):
    def __init__(self, rule: str, fix: str = ""):
        super().__init__(rule)
        self.rule = rule
        self.fix = fix


def blank(v) -> bool:
    return v is None or (isinstance(v, float) and v != v) or (isinstance(v, str) and not v.strip())


# ---------------------------------------------------------------- text
def clean_text(v) -> str:
    if blank(v):
        return ""
    s = re.sub(r"\s+", " ", str(v)).strip()
    return s


def title_case(v) -> str:
    """Fix names typed all-lower or all-upper; leave mixed case alone."""
    s = clean_text(v)
    if s and (s.islower() or s.isupper()):
        small = {"de", "du", "des", "la", "le", "les", "et", "d'", "l'", "van", "der"}
        words = s.lower().split(" ")
        s = " ".join(w if (i and w in small) else w[:1].upper() + w[1:] for i, w in enumerate(words))
        s = re.sub(r"\b(Srl|Sa|Nv|Bv|Sprl|Gmbh|Spa|Sas|Ag|Ltd)\b", lambda m: m.group(1).upper() if m.group(1) != "Gmbh" else "GmbH", s)
    return s


LEGAL_FORMS = r"\b(srl|sprl|sa|nv|bv|bvba|gmbh|spa|sas|ag|ltd|scrl|asbl|vzw)\b"


def name_key(v) -> str:
    """Normalised name for fuzzy duplicate detection: no accents, legal form, punctuation or case."""
    s = unicodedata.normalize("NFKD", clean_text(v)).encode("ascii", "ignore").decode().lower()
    s = s.replace(".", "")                 # N.V. -> nv, S.A. -> sa
    s = re.sub(r"[\-,'&]", " ", s)
    s = re.sub(LEGAL_FORMS, " ", s)
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- VAT
EU_VAT_PATTERNS = {
    "BE": r"[01]\d{9}", "NL": r"\d{9}B\d{2}", "FR": r"[0-9A-Z]{2}\d{9}", "DE": r"\d{9}", "LU": r"\d{8}",
    "IT": r"\d{11}", "ES": r"[0-9A-Z]\d{7}[0-9A-Z]", "AT": r"U\d{8}",
}


def be_check_ok(ten_digits: str) -> bool:
    """Belgian enterprise/VAT number check: 97 - (first 8 digits mod 97) == last 2 digits.

    Verified against python-stdnum (stdnum.be.vat) and the Austrian BMF construction rules
    for BE numbers; see docs/environments.md, 'Open questions verified'.
    """
    return 97 - (int(ten_digits[:8]) % 97) == int(ten_digits[8:])


def normalise_vat(raw, country: str = "BE") -> str:
    """Return VAT in Odoo's compact form (e.g. BE0123456749). Raises RuleError if invalid.

    Accepts 'BE 0123.456.749', '0123456749', 'be0123456749', old 9-digit Belgian numbers.
    """
    if blank(raw):
        raise RuleError("vat_missing", "Ask the customer for their VAT number or confirm they are not VAT-registered")
    s = re.sub(r"[\s.\-/]", "", str(raw)).upper()
    prefix = s[:2] if s[:2].isalpha() else (country or "BE").upper()
    body = s[2:] if s[:2].isalpha() else s
    if prefix == "BE":
        if len(body) == 9 and body.isdigit():
            body = "0" + body               # pre-2007 9-digit numbers
        if not re.fullmatch(EU_VAT_PATTERNS["BE"], body):
            raise RuleError("vat_format", "Belgian VAT must be BE + 10 digits starting with 0 or 1")
        if not be_check_ok(body):
            raise RuleError("vat_checksum", "Check digits fail (mod 97): verify the number on the KBO/BCE public search")
        return "BE" + body
    if prefix in EU_VAT_PATTERNS:
        if not re.fullmatch(EU_VAT_PATTERNS[prefix], body):
            raise RuleError("vat_format", f"{prefix} VAT number has the wrong format; verify on VIES")
        try:                                  # same library Odoo's base_vat uses, so Odoo will accept it
            from stdnum.eu import vat as euvat
            if not euvat.is_valid(prefix + body):
                raise RuleError("vat_checksum", f"{prefix} check digits fail; verify on VIES")
        except ImportError:
            pass
        return prefix + body
    if prefix in ("CH", "CHE"):
        from stdnum.ch import vat as chvat
        try:
            return chvat.format(chvat.validate(str(raw)))   # 'CHE-123.456.788 MWST', the form Odoo expects
        except Exception:
            raise RuleError("vat_checksum", "Swiss UID/VAT invalid; verify on uid.admin.ch")
    raise RuleError("vat_country", f"Unknown VAT country prefix '{prefix}'")


# ---------------------------------------------------------------- numbers
_US = re.compile(r"^-?\d{1,3}(,\d{3})+(\.\d+)?$|^-?\d+\.\d+$")
_EU = re.compile(r"^-?\d{1,3}(\.\d{3})+(,\d+)?$|^-?\d+,\d+$")


def number_style(v) -> str | None:
    """'us', 'eu', 'plain' or None (ambiguous like '1,234' or '1.234')."""
    if isinstance(v, (int, float)) and not blank(v):
        return "plain"
    s = clean_text(v).replace(" ", "").replace("€", "")
    if re.fullmatch(r"-?\d+", s):
        return "plain"
    if re.fullmatch(r"-?\d{1,3}[.,]\d{3}", s):
        return None                         # 1,234 / 1.234: thousands or decimals?
    if _EU.fullmatch(s) and not _US.fullmatch(s):
        return "eu"
    if _US.fullmatch(s) and not _EU.fullmatch(s):
        return "us"
    return None


def column_locale(values) -> str:
    """Dominant decimal style of a column among unambiguous text values ('eu' or 'us')."""
    eu = sum(1 for v in values if isinstance(v, str) and number_style(v) == "eu")
    us = sum(1 for v in values if isinstance(v, str) and number_style(v) == "us")
    return "eu" if eu > us else "us"


def parse_amount(v, locale: str | None = None, allow_blank: bool = False) -> float | None:
    if blank(v):
        if allow_blank:
            return None
        raise RuleError("amount_missing", "Fill in the amount")
    if isinstance(v, (int, float)):
        return round(float(v), 6)
    s = clean_text(v).replace(" ", "").replace("€", "")
    style = number_style(s)
    if style is None:
        # Ambiguous on its own. Only a column whose values are *mixed* gives no safe answer,
        # so we refuse rather than guess (rule from the brief: reject ambiguous values).
        whole = s.replace(",", "").replace(".", "")
        dec = s.replace(",", ".")
        raise RuleError("amount_ambiguous", f"'{s}' could mean {dec} or {whole}: confirm with the client")
    if style == "eu":
        s = s.replace(".", "").replace(",", ".")
    elif style == "us":
        s = s.replace(",", "")
    try:
        return round(float(s), 6)
    except ValueError:
        raise RuleError("amount_invalid", f"'{v}' is not a number")


# ---------------------------------------------------------------- dates
def parse_date(v) -> date:
    if blank(v):
        raise RuleError("date_missing", "Fill in the date")
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)):         # Excel serial
        return date(1899, 12, 30) + timedelta(days=int(v))
    s = clean_text(v)
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y", "%d-%m-%Y", "%d-%m-%y", "%d/%m/%y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise RuleError("date_invalid", f"'{s}' is not a recognised date (use DD/MM/YYYY)")


# ---------------------------------------------------------------- units, taxes, terms
UOM_MAP = {
    "kg": "kg", "kgs": "kg", "kilo": "kg", "kilos": "kg", "kilogramme": "kg", "1000 g": "kg", "1000g": "kg",
    "g": "g", "gr": "g", "gramme": "g",
    "unité": "unit", "unite": "unit", "unit": "unit", "units": "unit", "u": "unit", "pce": "unit", "pc": "unit", "pièce": "unit",
    "boîte": "box", "boite": "box", "box": "box",
    "sac 60 kg": "bag60", "bag 60 kg": "bag60",
}


def map_uom(v) -> str:
    key = clean_text(v).lower()
    if key not in UOM_MAP:
        raise RuleError("uom_unknown", f"Map '{clean_text(v)}' to kg, g, Unité, Boîte or Sac 60 kg")
    return UOM_MAP[key]


BE_VAT_RATES = {0.0, 6.0, 12.0, 21.0}


def parse_rate(v) -> float:
    s = clean_text(v).replace("%", "").replace(",", ".")
    try:
        r = float(s)
    except ValueError:
        raise RuleError("tax_invalid", f"'{v}' is not a VAT rate")
    if r < 1 and r != 0:
        r *= 100
    if r not in BE_VAT_RATES:
        raise RuleError("tax_rate_not_be", f"{r:g}% is not a Belgian VAT rate (0, 6, 12, 21)")
    return r


def map_payment_term(v) -> str:
    """Map free-text terms to the payment terms that exist in a standard Odoo database."""
    s = clean_text(v).lower()
    if s in ("comptant", "immediate", "immédiat", "cash", "5 jours"):
        return "immediate"
    if "fin de mois" in s:
        return "30_eom"
    m = re.search(r"(\d+)\s*(j|jours|days|d)\b", s)
    if m:
        d = int(m.group(1))
        return {15: "15", 21: "21", 30: "30", 45: "45", 60: "60"}.get(d, "30" if d < 45 else "45")
    if "semaine" in s:
        return "45"
    if "mois" in s:
        return "60"
    return "30"


def lead_time_days(v) -> int:
    s = clean_text(v).lower()
    m = re.search(r"(\d+)", s)
    n = int(m.group(1)) if m else 14
    if "semaine" in s or "week" in s:
        return n * 7
    if "mois" in s or "month" in s:
        return n * 30
    return n


def check_total(ht: float, tva: float, ttc: float, rate: float) -> None:
    if abs(ht + tva - ttc) > 0.01:
        raise RuleError("total_mismatch", f"HT {ht:.2f} + TVA {tva:.2f} = {ht + tva:.2f}, not {ttc:.2f}")
    if abs(round(ht * rate / 100, 2) - tva) > 0.011:
        raise RuleError("tax_amount_mismatch", f"{rate:g}% of {ht:.2f} is {ht * rate / 100:.2f}, not {tva:.2f}")
