# Automation workflow
1. Export bookings to CSV (columns in examples/bookings.csv).
2. Run: python -m catering_plate_guard bookings.csv --today YYYY-MM-DD --strict
3. Morning: act on ADVANCE_SHORTFALL and FINAL_COUNT_DEADLINE_PASSED first.
4. Before market purchase: confirm final count lock and waiter count.
5. After the event: enter guests_actual and balance_paid, rerun, settle balance.
6. Cancelled bookings: pay refund_outstanding only after human approval.
