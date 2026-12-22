"""Optional Supabase cache. Does nothing without SUPABASE_URL and SUPABASE_KEY."""
import os
import sys

TABLE = "enrichment_cache"


def get_client():
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY")
    if not (url and key):
        return None
    try:
        from supabase import create_client
        return create_client(url, key)
    except Exception as e:
        print(f"warning: Supabase unavailable: {type(e).__name__}", file=sys.stderr)
        return None


def load(client, cache_key):
    if client is None:
        return None
    try:
        rows = client.table(TABLE).select("enrichment").eq("cache_key", cache_key).limit(1).execute().data
        return rows[0]["enrichment"] if rows else None
    except Exception as e:
        print(f"warning: Supabase read failed: {type(e).__name__}: {e}", file=sys.stderr)
        return None


def save(client, cache_key, account, model, enrichment):
    if client is None:
        return
    try:
        client.table(TABLE).upsert({
            "cache_key": cache_key, "account_id": account["account_id"],
            "company_name": account.get("name"), "model": model, "enrichment": enrichment,
        }).execute()
    except Exception as e:
        print(f"warning: Supabase write failed: {type(e).__name__}: {e}", file=sys.stderr)
