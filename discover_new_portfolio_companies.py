"""Discover new portfolio companies from the PE firms already in Supabase."""

import argparse
import os
import re
from datetime import datetime, timezone

import requests

import map_portfolio_companies as mapper


def normalized_name(value):
    return " ".join(re.findall(r"[^\W_]+", (value or "").casefold()))


def read_rows(api_url, headers, table, columns, order):
    rows = []
    page_size = 200
    while True:
        response = requests.get(
            f"{api_url}/{table}", headers=headers, timeout=30,
            params={
                "select": columns, "order": order,
                "limit": page_size, "offset": len(rows),
            },
        )
        response.raise_for_status()
        page = response.json()
        rows.extend(page)
        if len(page) < page_size:
            return rows


def insert_company(api_url, headers, record):
    response = requests.post(
        f"{api_url}/portfolio_companies",
        headers={
            **headers,
            "Prefer": "resolution=ignore-duplicates,return=representation",
        },
        params={"on_conflict": "company_key"},
        json=record,
        timeout=30,
    )
    response.raise_for_status()
    return bool(response.json())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--firms-per-run", type=int, default=5, choices=range(1, 21))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
    supabase_key = os.getenv("SUPABASE_KEY")
    if not all([supabase_url, supabase_key, mapper.EXA_API_KEY, mapper.DEEPSEEK_API_KEY]):
        raise SystemExit("Set SUPABASE_URL, SUPABASE_KEY, EXA_API_KEY and DEEPSEEK_API_KEY.")

    api_url = f"{supabase_url}/rest/v1"
    headers = {"apikey": supabase_key}
    if not supabase_key.startswith("sb_secret_"):
        headers["Authorization"] = f"Bearer {supabase_key}"

    firms = read_rows(
        api_url, headers, "pe_firms", "id,firm_name,domain,website,portfolio_page", "id.asc"
    )
    if not firms:
        raise SystemExit("Supabase returned no PE firms.")

    existing = read_rows(
        api_url, headers, "portfolio_companies", "id,pe_firm_id,company_name,domain", "id.asc"
    )
    domains = {mapper.normalize_domain(row["domain"]) for row in existing} - {""}
    names = {normalized_name(row["company_name"]) for row in existing} - {""}
    width = min(args.firms_per_run, len(firms))
    day = datetime.now(timezone.utc).date().toordinal()
    start = day * width % len(firms)
    batch = (firms + firms)[start:start + width]

    columns = (
        "company_name", "domain", "website", "industry", "business_description",
        "target_customers", "headquarters", "ownership_status", "ownership_evidence",
        "ownership_source_url", "acquisition_date", "fit_score", "fit_reason",
        "potential_loopster_use_case", "source_url", "evidence_excerpt", "signal_status",
        "verification_status", "researched_at",
    )
    fresh = 0
    for firm in batch:
        print(f"Searching {firm['firm_name']}")
        known = [
            row["company_name"] for row in existing
            if row["pe_firm_id"] == firm["id"] and row["company_name"]
        ]
        results = mapper.search_portfolio(firm, known)
        for company in mapper.extract_companies(firm, results, known):
            domain = mapper.normalize_domain(company["domain"])
            name = normalized_name(company["company_name"])
            if not name or (domain and domain in domains) or name in names:
                continue

            record = {column: company.get(column) for column in columns}
            record["company_key"] = mapper.company_key(company)
            record["pe_firm_id"] = firm["id"]
            added = args.dry_run or insert_company(api_url, headers, record)
            if domain:
                domains.add(domain)
            names.add(name)
            if added:
                fresh += 1
                label = "Would add" if args.dry_run else "Added"
                print(f"  {label}: {company['company_name']} (fit {company['fit_score']}/100)")

    label = "New matches (dry run)" if args.dry_run else "New companies saved"
    print(f"{label}: {fresh}")


if __name__ == "__main__":
    main()
