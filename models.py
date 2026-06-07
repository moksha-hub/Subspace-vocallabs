from dataclasses import dataclass, field
from typing import Any, Optional

@dataclass
class Company:
    domain: str
    name: str
    industry: Optional[str] = None
    source: str = "unknown"
    apollo_id: Optional[str] = None
    employee_count: Optional[int] = None

@dataclass
class Contact:
    first_name: str
    last_name: str
    title: str
    company_domain: str
    company_name: str
    linkedin_url: Optional[str] = None
    email: Optional[str] = None
    email_verified: bool = False
    email_status: Optional[str] = None
    person_id: Optional[str] = None
    source: str = "unknown"
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass
class EmailResult:
    contact: Contact
    message_id: Optional[str] = None
    status: str = "pending"  # sent | failed | skipped
    error: Optional[str] = None
