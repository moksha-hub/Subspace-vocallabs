# Automated Outreach Pipeline

Single-command CLI for the take-home outreach flow:

1. TheCompaniesAPI finds lookalike companies from one seed domain.
2. Prospeo finds decision-makers and LinkedIn URLs for those companies.
3. Prospeo or Eazyreach resolves verified work emails.
4. Brevo sends personalized outreach after a safety checkpoint.

## Setup

Create `.env` in this folder:

```env
THECOMPANIESAPI_KEY=...
PROSPEO_API_KEY=...
BREVO_API_KEY=...
SENDER_EMAIL=you@yourdomain.com
SENDER_NAME=Your Name
REPLY_TO_EMAIL=you@yourdomain.com

# Optional
EMAIL_RESOLVER=prospeo
EAZYREACH_API_KEY=...
EAZYREACH_RESOLVE_URL=...
MAX_LOOKALIKE_COMPANIES=5
MAX_CONTACTS_PER_COMPANY=2
```

`EMAIL_RESOLVER=prospeo` is the current default because the local account has Prospeo configured. To use Eazyreach, set `EMAIL_RESOLVER=eazyreach`, `EAZYREACH_API_KEY`, and `EAZYREACH_RESOLVE_URL` from the Eazyreach docs/account.

The original assignment mentions Ocean.io. This implementation uses TheCompaniesAPI for the same first-stage job: starting with one seed domain and returning similar company domains. The rest of the pipeline stays the same.

Install dependencies:

```bash
pip install -r requirements.txt
```

## Commands

Run the full live pipeline and ask before sending:

```bash
python main.py example.com
```

Run sourcing and enrichment but never send:

```bash
python main.py example.com --dry-run
```

Run a deterministic local demo without external API calls:

```bash
python main.py example.com --mock
```

Skip the final confirmation prompt only when you are sure:

```bash
python main.py example.com --yes
```

## Safety And Resilience

- The CLI validates the input domain before any API call.
- Every external request has a timeout and retry handling for rate-limit/server failures.
- Each stage tolerates partial failures and continues with valid records.
- Company domains, LinkedIn URLs, and emails are deduplicated before handoff.
- Emails are previewed before Brevo sends anything.
- Dry-run and mock modes never call Brevo.

## Tests

```bash
python -m unittest discover -s tests
```
