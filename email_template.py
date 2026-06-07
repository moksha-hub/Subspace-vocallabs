from html import escape

from models import Contact

def get_subject(contact: Contact) -> str:
    company = contact.company_name or contact.company_domain
    return f"{contact.first_name}, quick idea for {company}"

def get_text_body(contact: Contact) -> str:
    company = contact.company_name or contact.company_domain
    title_context = f" in your role as {contact.title}" if contact.title else ""
    return f"""Hi {contact.first_name},

I was looking at {company} and thought you might be close to the outbound motion{title_context}.

I built a small workflow that starts from one strong customer domain, finds similar accounts, identifies senior buyers, resolves verified work emails, and sends tailored outreach without handoffs.

If improving list-building or first-touch quality is on your radar, would a quick 10-minute walkthrough next week be useful?

Best,
Mokshagna
Moksha Vocallabs
"""

def get_html_body(contact: Contact) -> str:
    text_body = get_text_body(contact)
    html = escape(text_body).replace('\n', '<br>')
    return f"<html><body><p>{html}</p></body></html>"
