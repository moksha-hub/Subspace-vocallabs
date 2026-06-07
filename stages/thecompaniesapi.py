import requests
from config import MAX_LOOKALIKE_COMPANIES, REQUEST_TIMEOUT_SECONDS, THECOMPANIESAPI_KEY
from models import Company
from utils import dedupe_by, normalize_domain, retry_request

@retry_request(max_retries=3)
def find_lookalikes(seed_domain: str) -> list[Company]:
    """
    Lookalike discovery using TheCompaniesAPI.com.
    Requires a free API key from https://www.thecompaniesapi.com/
    """
    seed_domain = normalize_domain(seed_domain)
    print(f"[*] Discovering companies similar to {seed_domain} via TheCompaniesAPI...")

    if not THECOMPANIESAPI_KEY:
        print("[!] THECOMPANIESAPI_KEY is not set. Please add it to your .env file.")
        return []

    url = f"https://api.thecompaniesapi.com/v1/companies/{seed_domain}"
    
    headers = {
        "Authorization": f"Basic {THECOMPANIESAPI_KEY}",
        "Content-Type": "application/json"
    }

    try:
        res = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS)
        try:
            data = res.json()
        except ValueError:
            print(f"[!] TheCompaniesAPI returned non-JSON response ({res.status_code}).")
            return []

        if res.status_code != 200:
            print(f"[!] TheCompaniesAPI Error: {data.get('message', res.text)}")
            return []

        similar_domains = data.get("companiesSimilar", [])

        companies = []
        for sim in similar_domains:
            if isinstance(sim, dict) and sim.get("domain"):
                try:
                    domain = normalize_domain(sim.get("domain"))
                except ValueError:
                    continue
                companies.append(
                    Company(
                        domain=domain,
                        name=sim.get("name") or domain.split(".")[0].replace("-", " ").title(),
                        industry=sim.get("industry") or data.get("industry") or "software",
                        source="thecompaniesapi"
                    )
                )

        companies = dedupe_by(companies, lambda c: c.domain)
        companies = companies[:MAX_LOOKALIKE_COMPANIES]

        print(f"[*] Found {len(companies)} real lookalike companies.")
        return companies

    except Exception as e:
        print(f"[!] TheCompaniesAPI failed: {e}")
        return []
