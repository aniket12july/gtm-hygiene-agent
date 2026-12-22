"""Account enrichment. Two interchangeable enrichers behind one interface.

MockEnricher: keyword rules, no network. Used for tests and offline demos.
GeminiEnricher: asks Gemini (through the OpenAI SDK) for JSON, then validates every field.

The model's answer is never trusted as-is: validate() rejects anything outside
the allowed values, and low-confidence answers are routed to a human.
"""
import json
import os
import re
import sys
import time
from dataclasses import dataclass, asdict

INDUSTRIES = ["Financial services", "Healthcare", "Manufacturing", "Technology",
              "Logistics", "Energy", "Retail", "Other"]
BANDS = ["1-50", "51-250", "251-1000", "1001-5000", "5000+", "unknown"]
CONFIDENCE_MIN = 0.7
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
GEMINI_MODEL = "gemini-3.8-flash"


@dataclass
class Enrichment:
    account_id: str
    industry: str
    headcount_band: str
    parent: str
    confidence: float
    reason: str
    source: str
    valid: bool = True

    def trusted(self):
        return self.valid and self.confidence >= CONFIDENCE_MIN

    def as_dict(self):
        return asdict(self)


def validate(raw):
    """Check a model answer. Return a clean dict or raise ValueError."""
    if not isinstance(raw, dict):
        raise ValueError("answer is not a JSON object")
    if raw.get("industry") not in INDUSTRIES:
        raise ValueError(f"industry not allowed: {raw.get('industry')!r}")
    if raw.get("headcount_band") not in BANDS:
        raise ValueError(f"headcount_band not allowed: {raw.get('headcount_band')!r}")
    try:
        conf = float(raw.get("confidence"))
    except (TypeError, ValueError):
        raise ValueError("confidence is not a number")
    if not 0.0 <= conf <= 1.0:
        raise ValueError("confidence outside 0..1")
    parent = raw.get("parent")
    if parent is not None and not isinstance(parent, str):
        raise ValueError("parent must be a string or null")
    reason = raw.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("reason is required")
    return {"industry": raw["industry"], "headcount_band": raw["headcount_band"],
            "parent": (parent or "").strip(), "confidence": conf, "reason": reason.strip()[:300]}


def failed(account_id, source, why):
    return Enrichment(account_id, "Other", "unknown", "", 0.0, f"enrichment failed: {why}", source, valid=False)


KEYWORDS = {
    "Financial services": ["bank", "versicherung", "kapital"],
    "Healthcare": ["klinik", "pharma", "medizin"],
    "Manufacturing": ["maschinenbau", "metall", "werkzeug"],
    "Technology": ["software", "systems", "cloud"],
    "Logistics": ["logistik", "transport", "spedition"],
    "Energy": ["energie", "netze", "solar"],
    "Retail": ["handel", "markt", "mode"],
}


class MockEnricher:
    """Keyword rules only. It cannot know headcount or parents, so it says 'unknown'."""
    name = "mock"

    def enrich(self, account):
        text = (account["name"] + " " + account.get("domain", "")).lower()
        for industry, words in KEYWORDS.items():
            hit = next((w for w in words if w in text), None)
            if hit:
                return Enrichment(account["account_id"], industry, "unknown", "", 0.85,
                                  f"name contains '{hit}'", "mock")
        return Enrichment(account["account_id"], "Other", "unknown", "", 0.3,
                          "no keyword matched", "mock")


SYSTEM = ("You classify B2B companies for a sales team. Answer with one JSON object only, "
          "no prose. If you do not recognise the company, give a low confidence. "
          "Never invent a parent company: use null when you are not sure.")


def build_prompt(account):
    return ("Company: {name}\nWebsite: {domain}\nCountry: {country}\n\n"
            "Return JSON with exactly these keys:\n"
            '"industry": one of {inds}\n'
            '"headcount_band": one of {bands}\n'
            '"parent": parent company name or null\n'
            '"confidence": number from 0 to 1 for how sure you are\n'
            '"reason": one short sentence').format(
        name=account["name"], domain=account.get("domain") or "unknown",
        country=account.get("country") or "unknown",
        inds=INDUSTRIES, bands=BANDS)


def parse_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    return json.loads(text)


class GeminiEnricher:
    """Calls Gemini through the OpenAI SDK. Needs GEMINI_API_KEY. The client is injectable for tests."""
    name = "gemini"

    def __init__(self, client=None, model=None, retries=1, delay=None):
        if delay is None:
            # Pause between requests to stay under free-tier rate limits. No pause for test clients.
            delay = float(os.environ.get("GEMINI_DELAY_SECONDS", "6")) if client is None else 0.0
        if client is None:
            key = os.environ.get("GEMINI_API_KEY")
            if not key:
                raise SystemExit("GEMINI_API_KEY is not set. Create a key at https://aistudio.google.com/apikey")
            from openai import OpenAI
            # max_retries: the SDK backs off and retries on rate limits (429) and server errors.
            client = OpenAI(api_key=key, base_url=GEMINI_BASE_URL, max_retries=5)
        self.client = client
        self.model = model or os.environ.get("GEMINI_MODEL", GEMINI_MODEL)
        self.retries = retries
        self.delay = delay

    def enrich(self, account):
        last = "unknown error"
        for _ in range(self.retries + 1):
            try:
                time.sleep(self.delay)
                reply = self.client.chat.completions.create(
                    model=self.model,
                    # The limit covers thinking tokens as well as the answer, so keep it generous.
                    max_tokens=2000,
                    reasoning_effort="low",
                    response_format={"type": "json_object"},
                    messages=[{"role": "system", "content": SYSTEM},
                              {"role": "user", "content": build_prompt(account)}])
                clean = validate(parse_json(reply.choices[0].message.content or ""))
                return Enrichment(account["account_id"], clean["industry"], clean["headcount_band"],
                                  clean["parent"], clean["confidence"], clean["reason"], "gemini")
            except Exception as e:  # network, bad JSON, bad values: all end in review
                last = f"{type(e).__name__}: {e}"
        print(f"warning: enrichment failed for {account['account_id']}: {last[:300]}", file=sys.stderr)
        return failed(account["account_id"], "gemini", last)


def get_enricher(kind):
    if kind == "mock":
        return MockEnricher()
    if kind == "gemini":
        return GeminiEnricher()
    raise ValueError(f"unknown enricher {kind!r}")
