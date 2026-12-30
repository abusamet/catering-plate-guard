import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from datetime import date
from catering_plate_guard.core import audit_bookings, read_csv, summarize, mask_phone
from catering_plate_guard.cli import main

TODAY=date(2026,12,31)
def row(**kw):
    base=dict(booking_id="B1",client="Fictional",phone="01700000009",event_date="2027-01-15",
      venue="Hall",menu="Kacchi",guests_booked="500",guests_final="",guests_actual="",
      minimum_guests="500",rate_per_plate="950",extra_plate_rate="950",vat_percent="15",
      service_percent="0",vat_included="no",advance_due="200000",advance_paid="200000",
      advance_due_date="2026-12-20",balance_paid="0",final_count_deadline="2027-01-10",
      final_count_locked="yes",waiters="20",cost_per_plate="700",status="booked",
      cancellation_fee_percent="",refund_paid="")
    base.update(kw); return base

def one(**kw): return audit_bookings([row(**kw)], today=TODAY)[0]

def test_ready_booking_total_with_vat():
    r=one(); assert r.verdict=="READY" and r.billable_plates==500
    assert r.subtotal==475000 and r.vat==71250 and r.total==546250 and r.balance_due==346250

def test_minimum_guest_shortfall_paid_for_empty_plates():
    r=one(guests_final="380")
    assert r.billable_plates==500 and r.shortfall_plates==120
    assert "PAID_FOR_EMPTY_PLATES" in r.flags

def test_extra_plates_at_extra_rate():
    r=one(status="completed",guests_actual="560",extra_plate_rate="1000",balance_paid="999999")
    assert r.extra_plates==60 and r.subtotal==500*950+60*1000
    assert "EXTRA_PLATES_BEYOND_CONTRACT" in r.flags

def test_extra_rate_not_agreed_flag():
    r=one(guests_actual="510",extra_plate_rate="")
    assert "EXTRA_PLATE_RATE_NOT_AGREED" in r.flags

def test_tax_ambiguity_flag_and_included():
    assert "TAX_INCLUSION_AMBIGUOUS" in one(vat_included="").flags
    r=one(vat_included="yes"); assert r.vat==0 and r.total==475000

def test_advance_shortfall():
    r=one(advance_paid="50000")
    assert r.advance_shortfall==150000 and "ADVANCE_SHORTFALL" in r.flags

def test_final_count_deadline_passed():
    r=one(final_count_locked="no",final_count_deadline="2026-12-28")
    assert "FINAL_COUNT_DEADLINE_PASSED" in r.flags

def test_waiter_shortfall():
    r=one(waiters="5"); assert r.waiters_required==20 and "WAITER_SHORTFALL" in r.flags

def test_margin_flags():
    assert "LOW_MARGIN_PER_PLATE" in one(cost_per_plate="900").flags
    assert "LOSS_PER_PLATE" in one(cost_per_plate="1000").flags
    assert one().margin_percent==26.3

def test_cancelled_refund_outstanding():
    r=one(status="cancelled",vat_included="yes",cancellation_fee_percent="10",refund_paid="0")
    # total 475000, fee 47500, paid 200000 -> refund due 152500
    assert r.refund_outstanding==152500 and r.verdict=="CANCELLED_REFUND_DUE"

def test_cancelled_terms_missing():
    r=one(status="cancelled")
    assert "CANCELLATION_TERMS_NOT_RECORDED" in r.flags

def test_kitchen_capacity_and_same_venue():
    rows=[row(booking_id="A"),row(booking_id="B")]
    res=audit_bookings(rows,today=TODAY,kitchen_capacity=800)
    assert all("KITCHEN_CAPACITY_EXCEEDED_THAT_DAY" in r.flags for r in res)
    assert all("SAME_VENUE_SAME_DATE_MULTIPLE_BOOKINGS" in r.flags for r in res)

def test_duplicate_id_and_missing_menu():
    res=audit_bookings([row(),row(menu="")],today=TODAY)
    assert "DUPLICATE_BOOKING_ID" in res[1].flags and "MENU_NOT_RECORDED" in res[1].flags

def test_phone_masked_and_bangla_digits():
    assert mask_phone("01700000009")=="***0009"
    r=one(guests_booked="৫০০",minimum_guests="৫০০"); assert r.billable_plates==500

def test_summary_and_csv_roundtrip():
    rows=read_csv(pathlib.Path(__file__).resolve().parents[1].joinpath("examples/bookings.csv").read_text())
    res=audit_bookings(rows,today=TODAY); s=summarize(res)
    assert s["bookings"]==4 and s["refund_outstanding"]>0 and s["advance_shortfall"]==60000

def test_cli_json_and_strict(capsys):
    p=str(pathlib.Path(__file__).resolve().parents[1]/"examples/bookings.csv")
    assert main([p,"--today","2026-12-31","--format","json"])==0
    assert "BK-001" in capsys.readouterr().out
    assert main([p,"--today","2026-12-31","--strict"])==2
