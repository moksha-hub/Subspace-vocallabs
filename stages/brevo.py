import time
from config import BREVO_API_KEY, BREVO_SEND_EMAIL_URL, REPLY_TO_EMAIL, SENDER_EMAIL, SENDER_NAME
from models import Contact, EmailResult
from email_template import get_subject, get_text_body, get_html_body
from utils import dedupe_by, is_valid_email, post_json, retry_request

@retry_request(max_retries=3)
def send_outreach_emails(contacts: list[Contact]) -> list[EmailResult]:
    print(f"[*] Dispatching {len(contacts)} personalized emails via Brevo...")

    results = []
    headers = {
        "accept": "application/json",
        "api-key": BREVO_API_KEY or "",
        "content-type": "application/json",
    }

    for contact in dedupe_by(contacts, lambda item: item.email):
        if not is_valid_email(contact.email):
            results.append(EmailResult(contact=contact, status="skipped", error="missing/invalid email"))
            continue

        payload = {
            "sender": {
                "name": SENDER_NAME,
                "email": SENDER_EMAIL
            },
            "to": [
                {
                    "email": contact.email,
                    "name": f"{contact.first_name} {contact.last_name}"
                }
            ],
            "subject": get_subject(contact),
            "htmlContent": get_html_body(contact),
            "textContent": get_text_body(contact),
            "tags": ["automated-outreach-pipeline"],
        }
        if REPLY_TO_EMAIL:
            payload["replyTo"] = {"email": REPLY_TO_EMAIL, "name": SENDER_NAME}

        try:
            data = post_json(BREVO_SEND_EMAIL_URL, headers=headers, payload=payload)

            results.append(EmailResult(
                contact=contact,
                message_id=data.get("messageId"),
                status="sent"
            ))
            time.sleep(0.5)
        except Exception as e:
            print(f"[!] Failed to send email to {contact.email}: {e}")
            results.append(EmailResult(
                contact=contact,
                status="failed",
                error=str(e)
            ))

    success_count = sum(1 for r in results if r.status == "sent")
    print(f"[*] Finished sending. {success_count}/{len(results)} attempted emails sent successfully.")
    return results
