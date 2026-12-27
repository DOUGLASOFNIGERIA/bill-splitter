import unittest
from splitter import BillLedger, cents, money


class BillSplitterTests(unittest.TestCase):
    def test_money_and_cents(self):
        self.assertEqual(cents("12.34"), 1234)
        self.assertEqual(cents("0.005"), 1)
        self.assertEqual(money(-1234), "-12.34")
        self.assertEqual(money(5), "0.05")

    def test_exact_balances_and_zero_sum(self):
        ledger = BillLedger()
        ledger.add("Dinner", "Alice", "60.00", ["Alice", "Bob", "Carol"])
        ledger.add("Taxi", "Bob", "18.00", ["Alice", "Bob"])
        balances = ledger.balances()
        self.assertEqual(sum(balances.values()), 0)
        # Alice paid 60, owes 20 + 9 => +31; Bob paid 18, owes 20 + 9 => -11; Carol owes 20 => -20
        self.assertEqual(balances, {"Alice": 3100, "Bob": -1100, "Carol": -2000})

    def test_settlement_conserves_balances_and_is_minimal(self):
        ledger = BillLedger()
        ledger.add("Groceries", "Alice", "100.00", ["Alice", "Bob", "Carol", "Dave"])
        ledger.add("Cleaning", "Bob", "40.00", ["Alice", "Bob"])
        plan = ledger.settlement_plan()
        self.assertEqual(len(plan), 3)  # 4 people with zero-sum -> at most n-1 transfers
        after = ledger.balances()
        for debtor, creditor, amount in plan:
            self.assertGreater(amount, 0)
            after[debtor] += amount
            after[creditor] -= amount
        self.assertTrue(all(v == 0 for v in after.values()))

    def test_odd_cent_distribution_is_exact(self):
        ledger = BillLedger()
        ledger.add("Coffee", "Alice", "10.00", ["Alice", "Bob", "Carol"])
        self.assertEqual(sum(ledger.balances().values()), 0)
        self.assertEqual(ledger.settlement_plan(), [("Bob", "Alice", 333), ("Carol", "Alice", 333)])

    def test_validation(self):
        ledger = BillLedger()
        with self.assertRaises(ValueError):
            ledger.add("Bad", "A", "0", ["A"])
        with self.assertRaises(ValueError):
            ledger.add("Bad", "A", "5", [])


if __name__ == "__main__":
    unittest.main()
