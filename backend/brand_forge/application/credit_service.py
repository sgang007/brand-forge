from __future__ import annotations

from brand_forge.application.ports import CreditLedgerRepository
from brand_forge.domain.entities import CreditLedgerEntry, LedgerEntryType, new_id
from brand_forge.domain.errors import InsufficientCreditsError


class CreditService:
    def __init__(self, ledger: CreditLedgerRepository):
        self.ledger = ledger

    def balance(self, tenant_id: str) -> int:
        total = 0
        for entry in self.ledger.list_for_tenant(tenant_id):
            if entry.entry_type in {LedgerEntryType.CREDIT_TOPUP, LedgerEntryType.CREDIT_REFUND}:
                total += entry.credits
            elif entry.entry_type == LedgerEntryType.CREDIT_DEBIT:
                total -= entry.credits
        return total

    def top_up(self, tenant_id: str, credits: int, description: str, provider_reference: str | None = None) -> CreditLedgerEntry:
        entry = CreditLedgerEntry(
            id=new_id("ledger"),
            tenant_id=tenant_id,
            entry_type=LedgerEntryType.CREDIT_TOPUP,
            credits=credits,
            description=description,
            provider_reference=provider_reference,
        )
        self.ledger.append(entry)
        return entry

    def debit(self, tenant_id: str, credits: int, description: str) -> CreditLedgerEntry:
        if credits > self.balance(tenant_id):
            raise InsufficientCreditsError("Insufficient credits.")
        entry = CreditLedgerEntry(
            id=new_id("ledger"),
            tenant_id=tenant_id,
            entry_type=LedgerEntryType.CREDIT_DEBIT,
            credits=credits,
            description=description,
        )
        self.ledger.append(entry)
        return entry

