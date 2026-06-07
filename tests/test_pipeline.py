import unittest
from unittest.mock import patch

from models import Company, Contact
from stages.prospeo import find_decision_makers, resolve_emails
from utils import dedupe_by, is_valid_email, normalize_domain


class UtilityTests(unittest.TestCase):
    def test_normalize_domain_accepts_urls(self):
        self.assertEqual(normalize_domain("https://www.Example.com/path"), "example.com")

    def test_normalize_domain_rejects_bad_values(self):
        with self.assertRaises(ValueError):
            normalize_domain("not a domain")

    def test_dedupe_by_keeps_first_unique_value(self):
        values = ["A@example.com", "a@example.com", "b@example.com"]
        self.assertEqual(dedupe_by(values, lambda value: value), ["A@example.com", "b@example.com"])

    def test_email_validation(self):
        self.assertTrue(is_valid_email("alex@example.com"))
        self.assertFalse(is_valid_email("alex@"))


class ProspeoStageTests(unittest.TestCase):
    def test_find_decision_makers_prefers_decision_titles_per_company(self):
        company = Company(domain="example.com", name="Example")
        response = {
            "error": False,
            "results": [
                {
                    "person": {
                        "first_name": "Jamie",
                        "last_name": "Rep",
                        "current_job_title": "Sales Manager",
                        "linkedin_url": "https://linkedin.com/in/jamie",
                        "person_id": "person-1",
                    }
                },
                {
                    "person": {
                        "first_name": "Ari",
                        "last_name": "Leader",
                        "current_job_title": "VP of Sales",
                        "linkedin_url": "https://linkedin.com/in/ari",
                        "person_id": "person-2",
                    }
                },
            ],
        }

        with patch("stages.prospeo.post_json", return_value=response), patch("stages.prospeo.time.sleep"):
            contacts = find_decision_makers([company])

        self.assertEqual(len(contacts), 1)
        self.assertEqual(contacts[0].first_name, "Ari")
        self.assertEqual(contacts[0].linkedin_url, "https://linkedin.com/in/ari")

    def test_resolve_emails_only_accepts_verified_valid_email(self):
        contacts = [
            Contact(
                first_name="Ari",
                last_name="Leader",
                title="VP Sales",
                company_domain="example.com",
                company_name="Example",
                linkedin_url="https://linkedin.com/in/ari",
                person_id="person-2",
            )
        ]
        response = {
            "error": False,
            "person": {"email": {"email": "ari@example.com", "status": "VERIFIED"}},
        }

        with patch("stages.prospeo.post_json", return_value=response), patch("stages.prospeo.time.sleep"):
            resolved = resolve_emails(contacts)

        self.assertEqual(len(resolved), 1)
        self.assertEqual(resolved[0].email, "ari@example.com")
        self.assertTrue(resolved[0].email_verified)


if __name__ == "__main__":
    unittest.main()
