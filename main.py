import argparse
import sys
from config import validate_config
from models import Company, Contact, EmailResult
from utils import normalize_domain, print_step
from stages.thecompaniesapi import find_lookalikes
from stages.prospeo import find_decision_makers, resolve_emails
from stages.brevo import send_outreach_emails
from email_template import get_text_body, get_subject


def print_preview(contacts):
    print("\n--- SAFETY CHECKPOINT: EMAIL PREVIEW ---")
    for idx, contact in enumerate(contacts):
        print(f"\n[Email {idx+1}] To: {contact.first_name} {contact.last_name} <{contact.email}>")
        print(f"Subject: {get_subject(contact)}")
        print("-" * 20)
        print(get_text_body(contact))
        print("-" * 20)
        
        # Only preview first 2
        if idx >= 1:
            print("\n... and more.")
            break


def print_summary(
    companies: list[Company],
    contacts: list[Contact],
    resolved_contacts: list[Contact],
    results: list[EmailResult] | None = None,
):
    print("\n--- PIPELINE SUMMARY ---")
    print(f"Companies found: {len(companies)}")
    print(f"Decision-makers found: {len(contacts)}")
    print(f"Verified emails resolved: {len(resolved_contacts)}")
    if results is not None:
        sent = sum(1 for result in results if result.status == "sent")
        failed = sum(1 for result in results if result.status == "failed")
        skipped = sum(1 for result in results if result.status == "skipped")
        print(f"Emails sent: {sent}")
        print(f"Emails failed: {failed}")
        print(f"Emails skipped: {skipped}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the automated outreach pipeline end to end."
    )
    parser.add_argument("seed_domain", help="Seed customer domain, e.g. example.com")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run sourcing and enrichment, show the safety checkpoint, but do not send emails.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the final confirmation prompt before sending.",
    )
    parser.add_argument(
        "--mock",
        action="store_true",
        help="Use deterministic sample data instead of calling external APIs.",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    try:
        seed_domain = normalize_domain(args.seed_domain)
        validate_config(dry_run=args.dry_run or args.mock, mock=args.mock)
    except Exception as e:
        print(f"Startup Error: {e}")
        sys.exit(1)

    print(f"Starting Automated Outreach Pipeline for seed: {seed_domain}")

    print_step("STAGE 1: LOOKALIKE DISCOVERY (THECOMPANIESAPI)")
    companies = _mock_companies(seed_domain) if args.mock else find_lookalikes(seed_domain)
    if not companies:
        print("No companies found. Exiting.")
        sys.exit(0)

    print_step("STAGE 2: PROSPECTING (PROSPEO)")
    contacts = _mock_contacts(companies) if args.mock else find_decision_makers(companies)
    if not contacts:
        print("No decision makers found. Exiting.")
        sys.exit(0)

    print_step("STAGE 3: EMAIL RESOLUTION (PROSPEO)")
    if args.mock:
        resolved_contacts = _mock_resolved_contacts(contacts)
    else:
        resolved_contacts = resolve_emails(contacts)

    if not resolved_contacts:
        print("Could not resolve any verified emails. Exiting.")
        sys.exit(0)

    print_preview(resolved_contacts)

    if args.dry_run or args.mock:
        print_summary(companies, contacts, resolved_contacts)
        print("\nDry run complete. No emails were sent.")
        sys.exit(0)

    if not args.yes:
        confirm = input(f"\nReady to send {len(resolved_contacts)} emails from your domain? [y/N]: ")
        if confirm.lower() != "y":
            print("Aborting send. Pipeline stopped safely.")
            sys.exit(0)

    print_step("STAGE 4: OUTREACH (BREVO)")
    results = send_outreach_emails(resolved_contacts)
    print_summary(companies, contacts, resolved_contacts, results)

    print("\nPipeline Complete!")


def _mock_companies(seed_domain: str) -> list[Company]:
    return [
        Company(domain="sample-crm.io", name="Sample CRM", industry="software", source="mock"),
        Company(domain="pipeline-labs.ai", name="Pipeline Labs", industry="software", source="mock"),
        Company(domain="revops-demo.com", name="RevOps Demo", industry="software", source="mock"),
    ]


def _mock_contacts(companies: list[Company]) -> list[Contact]:
    contacts = []
    for company in companies[:2]:
        contacts.append(
            Contact(
                first_name="Alex",
                last_name=company.name.split()[0],
                title="VP of Sales",
                company_domain=company.domain,
                company_name=company.name,
                linkedin_url=f"https://www.linkedin.com/in/{company.domain.replace('.', '-')}-alex",
                person_id=f"mock-{company.domain}",
                source="mock",
            )
        )
    return contacts


def _mock_resolved_contacts(contacts: list[Contact]) -> list[Contact]:
    for contact in contacts:
        contact.email = f"{contact.first_name.lower()}@{contact.company_domain}"
        contact.email_verified = True
        contact.email_status = "VERIFIED"
    return contacts


if __name__ == "__main__":
    main()
