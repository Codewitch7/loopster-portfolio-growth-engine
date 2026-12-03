
import os
import requests
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")


def fetch_table(table, params=None):
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise RuntimeError("Supabase credentials missing.")

    headers = {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json"
    }

    if not SUPABASE_KEY.startswith("sb_secret_"):
        headers["Authorization"] = f"Bearer {SUPABASE_KEY}"

    response = requests.get(
        f"{SUPABASE_URL}/rest/v1/{table}",
        headers=headers,
        params=params or {"select": "*"},
        timeout=30
    )

    response.raise_for_status()
    return pd.DataFrame(response.json())


def load_atlas_data():
    firms = fetch_table("pe_firms")
    companies = fetch_table("portfolio_companies")
    signals = fetch_table("growth_signals")
    runs = fetch_table("pipeline_runs")

    return {
        "firms": firms,
        "companies": companies,
        "signals": signals,
        "runs": runs
    }


def get_portfolio(data, firm_id):
    companies = data["companies"]

    return companies[
        companies["pe_firm_id"] == firm_id
    ].copy()


def get_portfolio_signals(data, firm_id):
    signals = data["signals"]

    if signals.empty:
        return signals

    return signals[
        signals["pe_firm_id"] == firm_id
    ].copy()


if __name__ == "__main__":
    print("\nPORTFOLIO GROWTH ENGINE")
    print("=" * 55)

    data = load_atlas_data()

    print(f"PE firms: {len(data['firms'])}")
    print(f"Portfolio companies: {len(data['companies'])}")
    print(f"Growth signals: {len(data['signals'])}")
    print(f"Pipeline runs: {len(data['runs'])}")

    print("\nPORTFOLIO BREAKDOWN")
    print("=" * 55)

    for _, firm in data["firms"].iterrows():
        portfolio = get_portfolio(data, firm["id"])
        signals = get_portfolio_signals(data, firm["id"])

        print(
            f"{firm['firm_name']:<35} "
            f"Companies: {len(portfolio):>3} | "
            f"Signals: {len(signals):>3}"
        )

    print("\nSUCCESS: Atlas database connection ready.")
