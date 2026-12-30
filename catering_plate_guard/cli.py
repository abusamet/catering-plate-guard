# SPDX-License-Identifier: MIT
"""CLI. Author: Abu Samet Ibna Haque."""
from __future__ import annotations
import argparse, csv, io, json, sys
from datetime import date
from .core import audit_bookings, read_csv, summarize

def main(argv=None):
    p=argparse.ArgumentParser(prog="catering-plate-guard", description="Audit catering bookings: minimum plates, extras, VAT/service ambiguity, advance, final-count lock, waiters, margin, refunds.")
    p.add_argument("csv_file", help="bookings CSV (see examples/bookings.csv)")
    p.add_argument("--today", help="YYYY-MM-DD, defaults to today")
    p.add_argument("--guests-per-waiter", type=int, default=25)
    p.add_argument("--kitchen-capacity", type=int, default=0, help="max plates per day across bookings; 0 = off")
    p.add_argument("--format", choices=["text","json","csv"], default="text")
    p.add_argument("--lang", choices=["en","bn"], default="en")
    p.add_argument("--strict", action="store_true", help="exit 2 if any booking needs action or money is outstanding")
    a=p.parse_args(argv)
    with open(a.csv_file, encoding="utf-8-sig") as fh: rows=read_csv(fh.read())
    today=date.fromisoformat(a.today) if a.today else None
    results=audit_bookings(rows, today=today, guests_per_waiter=a.guests_per_waiter, kitchen_capacity=a.kitchen_capacity)
    s=summarize(results)
    if a.format=="json":
        print(json.dumps({"summary":s,"bookings":[r.to_dict() for r in results]}, ensure_ascii=False, indent=2))
    elif a.format=="csv":
        out=io.StringIO(); w=csv.writer(out)
        w.writerow(["booking_id","event_date","verdict","flags","billable_plates","total","paid","balance_due","refund_outstanding"])
        for r in results: w.writerow([r.booking_id,r.event_date,r.verdict,";".join(r.flags),r.billable_plates,r.total,r.paid,r.balance_due,r.refund_outstanding])
        sys.stdout.write(out.getvalue())
    else:
        for r in results:
            print(f"{r.booking_id} {r.event_date} {r.verdict} plates={r.billable_plates} total=Tk{r.total:,.0f} paid=Tk{r.paid:,.0f} balance=Tk{r.balance_due:,.0f}" + (f" flags={','.join(r.flags)}" if r.flags else ""))
            print("  " + (r.draft_bn if a.lang=="bn" else r.draft_en))
        print(f"Summary: {s['bookings']} bookings, {s['action_needed']} action needed, {s['ready']} ready, "
              f"{s['billable_plates']} billable plates, balance due Tk{s['balance_due']:,.0f}, "
              f"advance shortfall Tk{s['advance_shortfall']:,.0f}, refund outstanding Tk{s['refund_outstanding']:,.0f}, "
              f"{s['empty_plates_paid_for']} empty plates paid for, {s['extra_plates']} extra plates.")
    if a.strict and (s["action_needed"] or s["balance_due"] or s["refund_outstanding"]):
        return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())
