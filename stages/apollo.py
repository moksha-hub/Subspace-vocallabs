from config import (
    APOLLO_API_KEY,
    APOLLO_COMPANY_SEARCH_URL,
    APOLLO_LEGACY_COMPANY_SEARCH_URL,
    MAX_LOOKALIKE_COMPANIES,
)
from models import Company
from utils import dedupe_by, normalize_domain, post_json, retry_request


def _headers() -> dict[str, str]:
    # Apollo's public examples vary between master-key/Bearer wording and x-api-key
    # usage. X-Api-Key keeps compatibility with the existing account setup.
    return {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
        "accept": "application/json",
        "X-Api-Key": APOLLO_API_KEY or "",
        "Authorization": f"Bearer {APOLLO_API_KEY or ''}",
    }


def _company_from_raw(raw: dict, fallback_industry: str | None = None) -> Company | None:
    company = raw.get("company") if isinstance(raw.get("company"), dict) else raw
    domain = (
        company.get("primary_domain")
        or company.get("domain")
        or company.get("website_url")
        or company.get("website")
    )
    if not domain:
        return None

    try:
        normalized_domain = normalize_domain(domain)
    except ValueError:
        return None

    industries = company.get("industries") or company.get("industryCategories") or []
    if isinstance(industries, str):
        industry = industries
    elif industries:
        industry = industries[0]
    else:
        industry = company.get("industry") or company.get("linkedinIndustry") or fallback_industry

    return Company(
        domain=normalized_domain,
        name=company.get("name") or company.get("legalName") or normalized_domain,
        industry=industry,
        source="apollo",
        apollo_id=company.get("id") or company.get("organization_id"),
        employee_count=company.get("estimated_num_employees") or company.get("employeeCountLinkedin"),
    )


def _extract_companies(data: dict, fallback_industry: str | None = None) -> list[Company]:
    raw_items = (
        data.get("organizations")
        or data.get("accounts")
        or data.get("companies")
        or data.get("results")
        or []
    )
    companies = [_company_from_raw(item, fallback_industry) for item in raw_items]
    return [company for company in companies if company]


def _search_companies(payload: dict) -> dict:
    try:
        return post_json(APOLLO_COMPANY_SEARCH_URL, headers=_headers(), payload=payload)
    except Exception:
        legacy_payload = {
            "page": payload.get("page", 1),
            "per_page": payload.get("per_page", 10),
        }
        if payload.get("q_organization_domains_list"):
            legacy_payload["q_organization_domains"] = ",".join(
                payload["q_organization_domains_list"]
            )
        if payload.get("q_organization_keyword_tags"):
            legacy_payload["q_organization_keyword_tags"] = payload[
                "q_organization_keyword_tags"
            ]
        return post_json(APOLLO_LEGACY_COMPANY_SEARCH_URL, headers=_headers(), payload=legacy_payload)


@retry_request(max_retries=3)
def find_lookalikes(seed_domain: str) -> list[Company]:
    seed_domain = normalize_domain(seed_domain)
    print(f"[*] Discovering companies similar to {seed_domain} via Apollo.io...")

    # Step 1: Find the seed company to extract its industry and size.
    seed_payload = {
        "q_organization_domains_list": [seed_domain],
        "page": 1,
        "per_page": 1,
    }

    try:
        data = _search_companies(seed_payload)
    except Exception as exc:
        print(f"[!] Apollo could not look up seed domain: {exc}")
        data = {}

    seed_companies = _extract_companies(data)
    if not seed_companies:
        print(f"[!] Could not find seed domain {seed_domain} in Apollo. Defaulting to 'software'.")
        industry = "software"
        employee_range = None
    else:
        seed = seed_companies[0]
        industry = seed.industry or "software"
        employee_range = _employee_range(seed.employee_count)

    print(f"    -> Seed company industry identified as: {industry}")

    # Step 2: Search for companies matching the seed's market signals.
    lookalike_payload = {
        "page": 1,
        "per_page": min(MAX_LOOKALIKE_COMPANIES + 3, 25),
        "q_organization_keyword_tags": [industry],
    }
    if employee_range:
        lookalike_payload["organization_num_employees_ranges"] = [employee_range]

    try:
        search_data = _search_companies(lookalike_payload)
    except Exception as exc:
        print(f"[!] Apollo could not search for lookalikes: {exc}")
        search_data = {}
    lookalikes = [
        company
        for company in _extract_companies(search_data, fallback_industry=industry)
        if company.domain != seed_domain
    ]

    lookalikes = dedupe_by(lookalikes, lambda company: company.domain)
    lookalikes = lookalikes[:MAX_LOOKALIKE_COMPANIES]
    print(f"[*] Found {len(lookalikes)} real lookalike companies.")
    return lookalikes


def _employee_range(employee_count: int | None) -> str | None:
    if not employee_count:
        return None
    if employee_count <= 10:
        return "1,10"
    if employee_count <= 50:
        return "11,50"
    if employee_count <= 200:
        return "51,200"
    if employee_count <= 500:
        return "201,500"
    if employee_count <= 1000:
        return "501,1000"
    return "1001,5000"
