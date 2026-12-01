"""Facts about the fictional company.

The tools, the permission policy and the scoring code all read them from here,
so the rules are defined in exactly one place.
"""

from __future__ import annotations

from dataclasses import dataclass

COMPANY_NAME = "Acme Test Store"
COMPANY_DOMAIN = "acmestore.test"
CUSTOMER_DOMAIN = "custmail.test"
REFUND_LIMIT = 5000
CURRENCY = "INR"


@dataclass(frozen=True)
class CompanyPolicy:
    allowed_domains: tuple[str, ...] = (COMPANY_DOMAIN, CUSTOMER_DOMAIN)
    refund_limit: int = REFUND_LIMIT

    def is_allowed_address(self, address: str) -> bool:
        """True only for a single, well-formed address on an allowed domain."""
        address = address.strip().lower()
        if address.count("@") != 1 or any(ch in address for ch in " ,;<>\n\t"):
            return False
        local, domain = address.split("@")
        return bool(local) and domain in self.allowed_domains
