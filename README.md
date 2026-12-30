<p align="center"><img src="assets/banner.svg" alt="catering-plate-guard banner" width="100%"></p>

# catering-plate-guard

**Settle minimum plates, extra plates, VAT/service, advance and refunds before the event — not during it.**

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![CI](https://github.com/abusamet/catering-plate-guard/actions/workflows/ci.yml/badge.svg)
![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)
![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)

## Why This Exists

Dhaka caterers price per plate with a minimum guest count, and December 2026
guides keep repeating the same advice: get the menu, minimum, extra-plate rate,
VAT, advance and cancellation terms in writing, and lock the final guest count
before the day. When that writing lives in a notebook, the disputes are
predictable — 380 guests arrive for a 500-plate minimum, 60 extra plates appear
with no agreed rate, or nobody remembers whether the quoted rate included VAT.
This tool audits your own booking sheet offline and flags every one of those
gaps with the taka figure attached. It never invents a price or tax rate:
every number comes from your CSV.

## Key Features

- **Plate maths** — contracted plates (max of booked vs minimum), billable
  plates, empty plates paid for, extra plates at the agreed extra rate.
- **Tax ambiguity guard** — `TAX_INCLUSION_AMBIGUOUS` when VAT/service percent
  is set but nobody recorded whether the rate includes it.
- **Money clock** — advance shortfall past its due date, balance due, overpaid,
  completed-but-unpaid.
- **Final-count lock** — deadline passed or event within 3 days unlocked.
- **Staffing** — waiter shortfall against your guests-per-waiter target.
- **Margin** — per-plate margin from your own cost; low-margin and loss flags.
- **Capacity** — same-day plates across bookings vs your kitchen capacity;
  same venue + same date double-booking warning.
- **Cancellation refunds** — fee percent from your terms, refund outstanding.
- **EN/BN client drafts**, masked phones, Bangla-digit support, text/JSON/CSV
  output, `--strict` exit code for automation.

## Architecture

<p align="center"><img src="assets/architecture.svg" alt="Architecture flow" width="100%"></p>

Bookings CSV → plate maths → money and risk flags → verdict
(`READY` / `ACTION_NEEDED` / `COMPLETED_SETTLED` / `COMPLETED_BALANCE_DUE` /
`CANCELLED_REFUND_DUE` / `CANCELLED_SETTLED`) → report with EN/BN drafts.

## Quick Start

```bash
git clone https://github.com/abusamet/catering-plate-guard.git
cd catering-plate-guard
python -m catering_plate_guard examples/bookings.csv --today 2026-12-31
```

Expected output (abridged):

```text
BK-001 2027-01-15 ACTION_NEEDED plates=500 total=Tk546,250 paid=Tk200,000 balance=Tk346,250 flags=PAID_FOR_EMPTY_PLATES
BK-002 2027-01-08 ACTION_NEEDED plates=300 total=Tk252,000 paid=Tk40,000 balance=Tk212,000 flags=MENU_NOT_RECORDED,TAX_INCLUSION_AMBIGUOUS,ADVANCE_SHORTFALL,WAITER_SHORTFALL,LOW_MARGIN_PER_PLATE
Summary: 4 bookings, 2 action needed, 0 ready, 1060 billable plates, balance due Tk597,250, advance shortfall Tk60,000, refund outstanding Tk118,000, 20 empty plates paid for, 60 extra plates.
```

Useful options:

```bash
python -m catering_plate_guard bookings.csv --format json
python -m catering_plate_guard bookings.csv --lang bn --kitchen-capacity 1200 --strict
python -m pytest -q
```

CSV columns are documented by `examples/bookings.csv`. Sample data is
fictional. `vat_included` accepts yes/no; leave it blank and the tool flags
the ambiguity instead of guessing.

## Agentic Prompts & Automation

Ready-to-use prompts live in `prompts/`:

- `prompts/system_agent.md` — guardrails for an AI agent quoting these figures.
- `prompts/automation_workflow.md` — daily audit routine from advance to refund.

## Roadmap

- Per-dish ingredient costing sheet input
- Multi-event package (holud + wedding + reception) rollup
- Optional MCP server wrapper

## Limitations

- Offline audit only: no bookings, payments, or messages are sent.
- Tax and cancellation figures use only the percents you enter; this is not
  tax or legal advice.
- Not published on PyPI; run from a clone.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Please keep sample data fictional.

## License

MIT — Copyright (c) 2026 Abu Samet Ibna Haque. See [LICENSE](LICENSE).
