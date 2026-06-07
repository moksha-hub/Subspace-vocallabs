import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
APOLLO_API_KEY = os.getenv("APOLLO_API_KEY")
PROSPEO_API_KEY = os.getenv("PROSPEO_API_KEY")
BREVO_API_KEY = os.getenv("BREVO_API_KEY")
THECOMPANIESAPI_KEY = os.getenv("THECOMPANIESAPI_KEY")

# Email Config
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
SENDER_NAME = os.getenv("SENDER_NAME", "Mokshagna")
REPLY_TO_EMAIL = os.getenv("REPLY_TO_EMAIL", SENDER_EMAIL)

# Application Config
MAX_LOOKALIKE_COMPANIES = int(os.getenv("MAX_LOOKALIKE_COMPANIES", "5"))
MAX_CONTACTS_PER_COMPANY = int(os.getenv("MAX_CONTACTS_PER_COMPANY", "2"))
REQUEST_TIMEOUT_SECONDS = int(os.getenv("REQUEST_TIMEOUT_SECONDS", "30"))

APOLLO_COMPANY_SEARCH_URL = os.getenv(
    "APOLLO_COMPANY_SEARCH_URL",
    "https://api.apollo.io/api/v1/mixed_companies/search",
)
APOLLO_LEGACY_COMPANY_SEARCH_URL = os.getenv(
    "APOLLO_LEGACY_COMPANY_SEARCH_URL",
    "https://api.apollo.io/v1/organizations/search",
)
PROSPEO_SEARCH_PERSON_URL = os.getenv(
    "PROSPEO_SEARCH_PERSON_URL",
    "https://api.prospeo.io/search-person",
)
PROSPEO_ENRICH_PERSON_URL = os.getenv(
    "PROSPEO_ENRICH_PERSON_URL",
    "https://api.prospeo.io/enrich-person",
)
BREVO_SEND_EMAIL_URL = os.getenv(
    "BREVO_SEND_EMAIL_URL",
    "https://api.brevo.com/v3/smtp/email",
)


def validate_config(*, dry_run: bool = False, mock: bool = False):
    if mock:
        return

    missing = []
    if not THECOMPANIESAPI_KEY:
        missing.append("THECOMPANIESAPI_KEY")
    if not PROSPEO_API_KEY:
        missing.append("PROSPEO_API_KEY")
    if not dry_run:
        if not BREVO_API_KEY:
            missing.append("BREVO_API_KEY")
        if not SENDER_EMAIL:
            missing.append("SENDER_EMAIL")

    if missing:
        raise ValueError(f"Missing required API keys in .env file: {', '.join(missing)}")
