import time
from config import (
    MAX_CONTACTS_PER_COMPANY,
    PROSPEO_API_KEY,
    PROSPEO_ENRICH_PERSON_URL,
    PROSPEO_SEARCH_PERSON_URL,
)
from models import Company, Contact
from utils import dedupe_by, is_valid_email, post_json, retry_request


DECISION_MAKER_KEYWORDS = (
    "ceo",
    "chief",
    "cfo",
    "coo",
    "cto",
    "cmo",
    "founder",
    "owner",
    "president",
    "vp",
    "vice president",
    "head",
    "director",
)


def _headers() -> dict[str, str]:
    return {
        "X-KEY": PROSPEO_API_KEY or "",
        "Content-Type": "application/json",
    }


def _is_decision_maker(title: str | None) -> bool:
    lowered = (title or "").lower()
    return any(keyword in lowered for keyword in DECISION_MAKER_KEYWORDS)


def _contact_from_result(item: dict, company: Company) -> Contact | None:
    person = item.get("person", item)
    first_name = (person.get("first_name") or "").strip()
    last_name = (person.get("last_name") or "").strip()
    title = person.get("current_job_title") or person.get("job_title") or ""
    linkedin_url = person.get("linkedin_url") or person.get("linkedin")

    if not first_name or not last_name or not linkedin_url:
        return None

    return Contact(
        first_name=first_name,
        last_name=last_name,
        title=title,
        company_domain=company.domain,
        company_name=company.name,
        linkedin_url=linkedin_url,
        person_id=person.get("id") or person.get("person_id"),
        source="prospeo",
        metadata={"decision_maker": _is_decision_maker(title)},
    )

@retry_request(max_retries=3)
def find_decision_makers(companies: list[Company]) -> list[Contact]:
    print(f"[*] Searching for decision makers at {len(companies)} companies via Prospeo...")

    all_contacts = []

    for company in companies:
        payload = {
            "page": 1,
            "filters": {
                "company": {
                    "websites": {
                        "include": [company.domain]
                    }
                }
            }
        }

        try:
            data = post_json(PROSPEO_SEARCH_PERSON_URL, headers=_headers(), payload=payload)

            if data.get("error"):
                print(f"[!] Prospeo search error for {company.domain}: {data.get('error_code')}")
                continue

            candidates = [
                contact
                for contact in (_contact_from_result(item, company) for item in data.get("results", []))
                if contact
            ]
            selected = [contact for contact in candidates if contact.metadata["decision_maker"]]
            if not selected and candidates:
                selected = candidates[:1]

            all_contacts.extend(selected[:MAX_CONTACTS_PER_COMPANY])
            time.sleep(1.5)
        except Exception as e:
            print(f"[!] Failed to find contacts for {company.domain}: {e}")
            continue

    all_contacts = dedupe_by(all_contacts, lambda contact: contact.linkedin_url)
    print(f"[*] Found {len(all_contacts)} total decision makers.")
    return all_contacts

@retry_request(max_retries=3)
def resolve_emails(contacts: list[Contact]) -> list[Contact]:
    print(f"[*] Resolving verified work emails for {len(contacts)} contacts...")
    
    resolved_contacts = []

    for contact in contacts:
        identity = _enrichment_identity(contact)
        if not identity:
            print(f"[!] Skipping {contact.first_name} {contact.last_name}: not enough data to enrich.")
            continue

        payload = {
            "only_verified_email": True,
            "enrich_mobile": False,
            "data": identity,
        }

        try:
            data = post_json(PROSPEO_ENRICH_PERSON_URL, headers=_headers(), payload=payload)

            if data.get("error"):
                print(f"[!] Resolution error for {contact.first_name}: {data.get('error_code')}")
                continue

            email = None
            status = None
            if "person" in data:
                email_data = data.get("person", {}).get("email", {})
                if isinstance(email_data, dict):
                    email = email_data.get("email")
                    status = email_data.get("status")
                elif isinstance(email_data, str):
                    email = email_data

            if is_valid_email(email) and (not status or status.upper() == "VERIFIED"):
                contact.email = email
                contact.email_verified = True
                contact.email_status = status or "VERIFIED"
                resolved_contacts.append(contact)
            else:
                print(f"[!] No verified email for {contact.first_name} {contact.last_name}.")

            time.sleep(1.5)
        except Exception as e:
            print(f"[!] Failed to resolve email for {contact.first_name} {contact.last_name}: {e}")
            continue

    resolved_contacts = dedupe_by(resolved_contacts, lambda contact: contact.email)
    print(f"[*] Successfully resolved {len(resolved_contacts)} emails.")
    return resolved_contacts


def _enrichment_identity(contact: Contact) -> dict[str, str]:
    if contact.person_id:
        return {"person_id": contact.person_id}
    if contact.linkedin_url:
        return {"linkedin_url": contact.linkedin_url}

    identity = {
        "first_name": contact.first_name,
        "last_name": contact.last_name,
        "company_website": contact.company_domain,
    }
    return {key: value for key, value in identity.items() if value}
