# SPDX-License-Identifier: MIT
"""Core audit logic. Author: Abu Samet Ibna Haque.

All rates, minimums, taxes and policies come from the user's own CSV.
Nothing here asserts a market price, a tax rate, or a legal rule.
"""
from __future__ import annotations
import csv, io, math
from dataclasses import dataclass, field, asdict
from datetime import date

def _f(v, default=0.0):
    try:
        s=str(v or "").strip().replace(",","").replace("৳","")
        # Bangla digits
        s=s.translate(str.maketrans("০১২৩৪৫৬৭৮৯","0123456789"))
        return float(s) if s else default
    except ValueError:
        return default

def _i(v, default=0):
    return int(round(_f(v, float(default))))

def _d(v):
    s=str(v or "").strip()
    if not s: return None
    try: return date.fromisoformat(s[:10])
    except ValueError: return None

def _yes(v):
    return str(v or "").strip().lower() in {"yes","y","true","1","হ্যাঁ","ha","haan"}

def mask_phone(p):
    s="".join(ch for ch in str(p or "") if ch.isdigit())
    return ("***"+s[-4:]) if len(s)>=4 else ("***" if s else "")

@dataclass
class BookingResult:
    booking_id:str; client:str; phone_masked:str; event_date:str; venue:str
    status:str; verdict:str; flags:list=field(default_factory=list)
    contracted_plates:int=0; billable_plates:int=0; extra_plates:int=0
    shortfall_plates:int=0; subtotal:float=0.0; vat:float=0.0; service:float=0.0
    total:float=0.0; paid:float=0.0; balance_due:float=0.0; overpaid:float=0.0
    advance_shortfall:float=0.0; refund_outstanding:float=0.0
    waiters:int=0; waiters_required:int=0; margin_per_plate:float=0.0
    margin_percent:float=0.0; estimated_margin:float=0.0
    draft_en:str=""; draft_bn:str=""
    def to_dict(self): return asdict(self)

def audit_bookings(rows, today=None, guests_per_waiter=25, kitchen_capacity=0, low_margin_percent=15.0):
    today=today or date.today()
    results=[]; seen_ids=set()
    # capacity / duplicate venue pre-pass
    by_date={}; by_venue_date={}
    parsed=[]
    for row in rows:
        r={ (k or "").strip().lower(): (v or "").strip() if isinstance(v,str) else v for k,v in row.items() if k}
        parsed.append(r)
        if str(r.get("status","booked")).lower()!="cancelled":
            ed=str(r.get("event_date",""))[:10]
            plates=max(_i(r.get("guests_actual")) or _i(r.get("guests_final")) or _i(r.get("guests_booked")), _i(r.get("minimum_guests")))
            by_date[ed]=by_date.get(ed,0)+plates
            key=(ed, str(r.get("venue","")).strip().lower())
            if key[1]: by_venue_date[key]=by_venue_date.get(key,0)+1
    for r in parsed:
        bid=str(r.get("booking_id","")).strip() or "(no-id)"
        status=str(r.get("status","booked")).strip().lower() or "booked"
        event=_d(r.get("event_date")); flags=[]
        booked=_i(r.get("guests_booked")); final=_i(r.get("guests_final")); actual=_i(r.get("guests_actual"))
        minimum=_i(r.get("minimum_guests")); rate=_f(r.get("rate_per_plate"))
        extra_rate=_f(r.get("extra_plate_rate")) or rate
        contracted=max(booked, minimum)
        served=actual or final or booked
        billable=max(contracted, served) if status!="cancelled" else contracted
        extra=max(0, served-contracted) if status!="cancelled" else 0
        shortfall=max(0, contracted-served) if (actual or final) else 0
        if bid in seen_ids: flags.append("DUPLICATE_BOOKING_ID")
        seen_ids.add(bid)
        if not str(r.get("menu","")).strip(): flags.append("MENU_NOT_RECORDED")
        if rate<=0: flags.append("RATE_MISSING")
        if booked<=0: flags.append("GUEST_COUNT_MISSING")
        if minimum>booked>0: flags.append("MINIMUM_ABOVE_BOOKED")
        if shortfall: flags.append("PAID_FOR_EMPTY_PLATES")
        if extra: flags.append("EXTRA_PLATES_BEYOND_CONTRACT")
        if extra and not _f(r.get("extra_plate_rate")): flags.append("EXTRA_PLATE_RATE_NOT_AGREED")
        subtotal=round(contracted*rate + extra*extra_rate,2)
        vat_pct=_f(r.get("vat_percent")); svc_pct=_f(r.get("service_percent"))
        vat_included_raw=str(r.get("vat_included","")).strip().lower()
        if (vat_pct or svc_pct) and vat_included_raw not in {"yes","no","y","n","true","false","1","0"}:
            flags.append("TAX_INCLUSION_AMBIGUOUS")
        included=_yes(vat_included_raw)
        vat=0.0 if included else round(subtotal*vat_pct/100,2)
        service=0.0 if included else round(subtotal*svc_pct/100,2)
        total=round(subtotal+vat+service,2)
        advance_due=_f(r.get("advance_due")); advance_paid=_f(r.get("advance_paid"))
        paid=round(advance_paid+_f(r.get("balance_paid")),2)
        advance_shortfall=0.0
        adv_date=_d(r.get("advance_due_date"))
        if status!="cancelled" and advance_paid<advance_due and (adv_date is None or adv_date<=today):
            advance_shortfall=round(advance_due-advance_paid,2); flags.append("ADVANCE_SHORTFALL")
        deadline=_d(r.get("final_count_deadline"))
        if status=="booked" and not _yes(r.get("final_count_locked")):
            if deadline and deadline<today: flags.append("FINAL_COUNT_DEADLINE_PASSED")
            elif event and 0<=(event-today).days<=3: flags.append("FINAL_COUNT_NOT_LOCKED_EVENT_NEAR")
        waiters=_i(r.get("waiters"))
        gpw=max(1,int(guests_per_waiter))
        waiters_required=math.ceil(billable/gpw) if billable else 0
        if status=="booked" and waiters and waiters<waiters_required: flags.append("WAITER_SHORTFALL")
        if status=="booked" and not waiters: flags.append("WAITERS_NOT_RECORDED")
        cost=_f(r.get("cost_per_plate"))
        margin_pp=round(rate-cost,2) if cost else 0.0
        margin_pct=round((rate-cost)/rate*100,1) if (cost and rate) else 0.0
        est_margin=round(subtotal-billable*cost,2) if cost else 0.0
        if cost and rate and margin_pct<0: flags.append("LOSS_PER_PLATE")
        elif cost and rate and margin_pct<low_margin_percent: flags.append("LOW_MARGIN_PER_PLATE")
        ed=str(r.get("event_date",""))[:10]
        if kitchen_capacity and status!="cancelled" and by_date.get(ed,0)>kitchen_capacity:
            flags.append("KITCHEN_CAPACITY_EXCEEDED_THAT_DAY")
        if status!="cancelled" and by_venue_date.get((ed,str(r.get("venue","")).strip().lower()),0)>1:
            flags.append("SAME_VENUE_SAME_DATE_MULTIPLE_BOOKINGS")
        refund_outstanding=0.0
        if status=="cancelled":
            fee=round(total*_f(r.get("cancellation_fee_percent"))/100,2)
            refund_due=max(0.0, round(paid-fee,2))
            refund_outstanding=max(0.0, round(refund_due-_f(r.get("refund_paid")),2))
            if refund_outstanding: flags.append("REFUND_OUTSTANDING")
            if not str(r.get("cancellation_fee_percent","")).strip(): flags.append("CANCELLATION_TERMS_NOT_RECORDED")
        balance_due=0.0 if status=="cancelled" else max(0.0, round(total-paid,2))
        overpaid=0.0 if status=="cancelled" else max(0.0, round(paid-total,2))
        if overpaid: flags.append("OVERPAID")
        if status=="completed" and balance_due: flags.append("COMPLETED_BALANCE_UNPAID")
        if status=="cancelled":
            verdict="CANCELLED_REFUND_DUE" if refund_outstanding else "CANCELLED_SETTLED"
        elif status=="completed":
            verdict="COMPLETED_BALANCE_DUE" if balance_due else "COMPLETED_SETTLED"
        elif flags:
            verdict="ACTION_NEEDED"
        else:
            verdict="READY"
        client=str(r.get("client","")).strip()
        draft_en=(f"Assalamu alaikum {client or 'sir/madam'}, for your event on {ed or 'the booked date'}: "
                  f"{billable} billable plates, total Tk {total:,.0f}, paid Tk {paid:,.0f}, "
                  f"balance Tk {balance_due:,.0f}. Please confirm the final guest count"
                  f"{' by '+str(deadline) if deadline else ''} so we can lock the menu and plates.")
        draft_bn=(f"আসসালামু আলাইকুম {client or ''}, {ed or 'বুকিংয়ের তারিখে'} আপনার অনুষ্ঠানের জন্য "
                  f"{billable} প্লেট হিসাব হয়েছে, মোট {total:,.0f} টাকা, পরিশোধিত {paid:,.0f} টাকা, "
                  f"বাকি {balance_due:,.0f} টাকা। অনুগ্রহ করে চূড়ান্ত অতিথি সংখ্যা নিশ্চিত করুন।")
        results.append(BookingResult(bid,client,mask_phone(r.get("phone")),ed,str(r.get("venue","")).strip(),
            status,verdict,flags,contracted,billable,extra,shortfall,subtotal,vat,service,total,paid,
            balance_due,overpaid,advance_shortfall,refund_outstanding,waiters,waiters_required,
            margin_pp,margin_pct,est_margin,draft_en,draft_bn))
    return results

def summarize(results):
    return {
        "bookings":len(results),
        "action_needed":sum(1 for r in results if r.verdict=="ACTION_NEEDED"),
        "ready":sum(1 for r in results if r.verdict=="READY"),
        "billable_plates":sum(r.billable_plates for r in results if r.status!="cancelled"),
        "total_value":round(sum(r.total for r in results if r.status!="cancelled"),2),
        "balance_due":round(sum(r.balance_due for r in results),2),
        "advance_shortfall":round(sum(r.advance_shortfall for r in results),2),
        "refund_outstanding":round(sum(r.refund_outstanding for r in results),2),
        "empty_plates_paid_for":sum(r.shortfall_plates for r in results),
        "extra_plates":sum(r.extra_plates for r in results),
    }

def read_csv(text):
    return list(csv.DictReader(io.StringIO(text)))
