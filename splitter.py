"""Fair group expense splitting with minimal settlement transfers.

Solves the everyday problem of settling group bills (roommates, trips, dinners):
tracks who paid for what, computes net balances, and produces the smallest
number of transfers that settles everyone up.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


def cents(amount) -> int:
    """Convert a currency amount to integer cents to avoid float drift."""
    return int((Decimal(str(amount)) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def money(value: int) -> str:
    sign = "-" if value < 0 else ""
    v = abs(value)
    return f"{sign}{v // 100}.{v % 100:02d}"


@dataclass
class Expense:
    description: str
    payer: str
    amount_cents: int
    participants: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class BillLedger:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else None
        self.expenses: list[Expense] = []
        if self.path and self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.expenses = [Expense(**e) for e in data.get("expenses", [])]

    def save(self) -> None:
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(
                json.dumps({"expenses": [e.to_dict() for e in self.expenses]}, indent=2) + "\n",
                encoding="utf-8",
            )

    def add(self, description: str, payer: str, amount, participants: list[str]) -> Expense:
        total = cents(amount)
        if total <= 0:
            raise ValueError("Amount must be positive")
        people = list(dict.fromkeys(p.strip() for p in participants if p.strip()))
        if not people:
            raise ValueError("At least one participant is required")
        if payer not in people:
            people.insert(0, payer)
        exp = Expense(description.strip(), payer.strip(), total, people)
        self.expenses.append(exp)
        self.save()
        return exp

    def balances(self) -> dict[str, int]:
        """Net cents per person: positive = owed to them, negative = they owe."""
        net: dict[str, int] = defaultdict(int)
        for exp in self.expenses:
            share, remainder = divmod(exp.amount_cents, len(exp.participants))
            # Distribute leftover cents deterministically so the sum is exact.
            for i, person in enumerate(exp.participants):
                net[person] -= share + (1 if i < remainder else 0)
            net[exp.payer] += exp.amount_cents
        return {k: v for k, v in net.items() if v != 0}

    def settlement_plan(self) -> list[tuple[str, str, int]]:
        """Greedy settlement that minimizes the number of transfers."""
        balances = self.balances()
        debtors = sorted(((p, -v) for p, v in balances.items() if v < 0), key=lambda x: (-x[1], x[0]))
        creditors = sorted(((p, v) for p, v in balances.items() if v > 0), key=lambda x: (-x[1], x[0]))
        transfers: list[tuple[str, str, int]] = []
        i = j = 0
        while i < len(debtors) and j < len(creditors):
            debtor, owe = debtors[i]
            creditor, due = creditors[j]
            amount = min(owe, due)
            transfers.append((debtor, creditor, amount))
            owe -= amount
            due -= amount
            if owe == 0:
                i += 1
            else:
                debtors[i] = (debtor, owe)
            if due == 0:
                j += 1
            else:
                creditors[j] = (creditor, due)
        return transfers


def main():
    parser = argparse.ArgumentParser(description="Split group expenses fairly")
    parser.add_argument("--file", default="bills.json", help="Ledger JSON file")
    sub = parser.add_subparsers(dest="cmd", required=True)

    add = sub.add_parser("add", help="Add an expense")
    add.add_argument("description")
    add.add_argument("payer")
    add.add_argument("amount", type=Decimal)
    add.add_argument("participants", nargs="+")

    sub.add_parser("balances", help="Show net balances")
    sub.add_parser("settle", help="Show minimal settlement transfers")

    args = parser.parse_args()
    ledger = BillLedger(args.file)
    if args.cmd == "add":
        exp = ledger.add(args.description, args.payer, args.amount, args.participants)
        print(f"Added {exp.description}: {money(exp.amount_cents)} paid by {exp.payer}")
    elif args.cmd == "balances":
        for person, amount in sorted(ledger.balances().items()):
            print(f"{person}: {money(amount)}")
    elif args.cmd == "settle":
        plan = ledger.settlement_plan()
        if not plan:
            print("All settled up.")
        for debtor, creditor, amount in plan:
            print(f"{debtor} -> {creditor}: {money(amount)}")


if __name__ == "__main__":
    main()
