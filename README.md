# Bill Splitter

Fairly split group expenses and settle up with the **fewest possible transfers**.

## The real-life problem
Roommates, travel groups and shared dinners accumulate messy IOUs. Dividing a
bill by hand loses cents, and paying everyone back individually creates more
transfers than necessary.

## What it does
- Records expenses (payer, amount, participants) in integer cents — no float drift.
- Computes exact net balances, distributing leftover cents deterministically.
- Generates a minimal settlement plan (at most *n - 1* transfers).
- Persists state to a local JSON file and provides a CLI.

## Usage
```bash
python splitter.py --file bills.json add "Groceries" Alice 84.50 Alice Bob Carol
python splitter.py --file bills.json add "Taxi" Bob 12.00 Alice Bob
python splitter.py --file bills.json balances
python splitter.py --file bills.json settle
```

## Tests
```bash
python -m unittest discover -v
```
