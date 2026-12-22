"""Name and domain normalisation. Everything downstream matches on these outputs."""
import re
import unicodedata
from urllib.parse import urlparse

LEGAL_TOKENS = {"gmbh", "ag", "kg", "se", "co", "mbh", "ltd", "inc", "llc",
                "ug", "ohg", "gbr", "kgaa", "und", "and"}
FREE_MAIL = {"gmail.com", "gmx.de", "gmx.net", "web.de", "outlook.com", "yahoo.com"}
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss",
                          "Ä": "ae", "Ö": "oe", "Ü": "ue"})


def normalize_name(name):
    """'Nord Energie GmbH & Co. KG' -> 'nord energie'."""
    if not name:
        return ""
    s = name.translate(_UMLAUTS)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(t for t in s.split() if t not in LEGAL_TOKENS)


def normalize_domain(value):
    """'https://www.Nord-Energie.de/kontakt' -> 'nord-energie.de'."""
    if not value or not value.strip():
        return ""
    v = value.strip().lower()
    if "//" not in v:
        v = "//" + v
    host = urlparse(v).netloc or ""
    host = host.split(":")[0]
    return host[4:] if host.startswith("www.") else host
