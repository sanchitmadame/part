import calendar
import json
import requests
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, getcontext
from apps.landlord.utils.hostfully_utils import HostfullyUtils
from django.core.cache import cache
from calendar import month_name
from concurrent.futures import ThreadPoolExecutor, as_completed

PROPERTY_MANAGER_COMMISSION_RATE = Decimal("0.20")


@dataclass
class NightlyRate:
    day: date
    net_amount: Decimal

def make_api_request(url: str, params: dict):
    try:
        time.sleep(1)
        # print(f"-> Calling API: {url} with params: {params}")
        response = requests.get(url, headers=HostfullyUtils.HEADERS, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"!! API Call Failed: {e}")
        if e.response:
            print(f"!! Server Response Body: {e.response.text}")
        return None

def get_available_nights(property_uid: str, year: int, month: int) -> int:
    first_day, num_days = date(year, month, 1), calendar.monthrange(year, month)[1]
    last_day = date(year, month, num_days)

    url = HostfullyUtils.create_url(f"property-calendar/{property_uid}")
    params = {"from": first_day.isoformat(), "to": last_day.isoformat()}
    response = make_api_request(url, params)

    if response is None:
        return num_days

    try:
        entries = response.get("calendars", [{}])[0].get("entries", [])
        blocked = sum(1 for e in entries if e.get("availability", {}).get("unavailable") and e.get("availability", {}).get("unavailabilityReason") != "BOOKING")
        return num_days - blocked
    except Exception as e:
        print(f"Error parsing calendar: {e}")
        return num_days

def get_owner_adjustments_total(property_uid: str, year: int, month: int) -> Decimal:
    first_day = date(year, month, 1)
    last_day = date(year, month, calendar.monthrange(year, month)[1])
    url = HostfullyUtils.create_url("owner-adjustments")
    params = {"propertyUid": property_uid, "dateFrom": first_day.isoformat(), "dateTo": last_day.isoformat()}
    response = make_api_request(url, params)
    if not response:
        return Decimal(0)
    adjustments = response.get("ownerAdjustments", [])
    return sum(Decimal(str(a.get("amount", 0))) for a in adjustments if isinstance(a, dict))

def get_owner_adjustments_total_for_year(property_uid: str, year: int,) -> Decimal:
    first_day = date(year, 1, 1)
    last_day = date(year, 12, 31)
    url = HostfullyUtils.create_url("owner-adjustments")
    params = {"propertyUid": property_uid, "dateFrom": first_day.isoformat(), "dateTo": last_day.isoformat()}
    response = make_api_request(url, params)
    if not response:
        return Decimal(0)
    adjustments = response.get("ownerAdjustments", [])
    return sum(Decimal(str(a.get("amount", 0))) for a in adjustments if isinstance(a, dict))


def get_and_process_bookings(property_uid: str, year: int, month: int):
    first_day_str = date(year, month, 1).isoformat()
    last_day_str = date(year, month, calendar.monthrange(year, month)[1]).isoformat()

    checkin_params = {"agencyUid": HostfullyUtils.AGENCY_UID, "propertyUid": property_uid, "checkInFrom": first_day_str, "checkInTo": last_day_str}
    checkout_params = {"agencyUid": HostfullyUtils.AGENCY_UID, "propertyUid": property_uid, "checkOutFrom": first_day_str, "checkOutTo": last_day_str}

    leads_url = HostfullyUtils.create_url("leads")
    checkin_resp = make_api_request(leads_url, checkin_params)
    checkout_resp = make_api_request(leads_url, checkout_params)
    checkin_leads = checkin_resp.get("leads", []) if checkin_resp else []
    checkout_leads = checkout_resp.get("leads", []) if checkout_resp else []

    leads = {l["uid"]: l for l in checkin_leads + checkout_leads if l.get("status") == "BOOKED"}
    if not leads:
        return []

    start = date(year, month, 1) - timedelta(days=45)
    end = date(year, month, 1) + timedelta(days=45)
    orders_url = HostfullyUtils.create_url("orders")
    orders_params = {"propertyUid": property_uid, "stayDateFrom": start.isoformat(), "stayDateTo": end.isoformat()}
    orders_resp = make_api_request(orders_url, orders_params)
    orders = orders_resp.get("orders", []) if orders_resp else []

    bookings = []
    for order in orders:
        if order.get("leadUid") not in leads:
            continue

        rent = order.get("rent", {})
        breakdowns = rent.get("rentBreakdowns", [])
        if not breakdowns:
            continue

        nightly_rates = [NightlyRate(day=datetime.strptime(n["nightlyDate"], "%Y-%m-%d").date(), net_amount=Decimal(str(n["nightlyAmount"]))) for n in breakdowns]
        nightly_rates.sort(key=lambda x: x.day)

        checkin_date = nightly_rates[0].day
        checkout_date = nightly_rates[-1].day + timedelta(days=1)

        fees = order.get("fees", {})
        pos_fee = Decimal(str(fees.get("cleaningFee", {}).get("netPrice", 0)))
        neg_fee = Decimal(0)
        for f in fees.get("otherFees", []):
            amt = Decimal(str(f.get("netPrice", 0)))
            if amt >= 0:
                pos_fee += amt
            else:
                neg_fee += amt

        commission = Decimal(str(order.get("channelCommission", {}).get("amount", 0)))
        net_rent = Decimal(str(rent.get("rentNetPrice", 0)))

        payout_before_pm = net_rent + pos_fee + neg_fee - commission
        host_payout = payout_before_pm * (1 - PROPERTY_MANAGER_COMMISSION_RATE)

        bookings.append({
            "uid": order["uid"],
            "property_uid": property_uid,
            "lead_uid": order["leadUid"],
            "checkin_date": checkin_date,
            "checkout_date": checkout_date,
            "total_revenue": Decimal(str(order.get("totalAmount", 0))),
            "total_tax": Decimal(str(order.get("totalTaxesAmount", 0))),
            "net_rent": net_rent,
            "positive_net_fees": pos_fee,
            "negative_net_fees": neg_fee,
            "total_commission": commission,
            "nightly_rates": nightly_rates,
            "host_payout_full_stay": host_payout
        })
    return bookings

def get_and_process_bookings_of_year(property_uid: str, year: int):
    # First day of the year
    first_day_str = date(year, 1, 1).isoformat()
    # Last day of the year (December 31)
    last_day_str = date(year, 12, 31).isoformat()
    # print(first_day_str,last_day_str)
    checkin_params = {"agencyUid": HostfullyUtils.AGENCY_UID, "propertyUid": property_uid, "checkInFrom": first_day_str, "checkInTo": last_day_str}
    checkout_params = {"agencyUid": HostfullyUtils.AGENCY_UID, "propertyUid": property_uid, "checkOutFrom": first_day_str, "checkOutTo": last_day_str}

    leads_url = HostfullyUtils.create_url("leads")
    checkin_resp = make_api_request(leads_url, checkin_params)
    # print(checkin_resp)
    checkout_resp = make_api_request(leads_url, checkout_params)
    checkin_leads = checkin_resp.get("leads", []) if checkin_resp else []
    checkout_leads = checkout_resp.get("leads", []) if checkout_resp else []

    leads = {l["uid"]: l for l in checkin_leads + checkout_leads if l.get("status") == "BOOKED"}
    if not leads:
        return []

    start = date(year, 1, 1) - timedelta(days=45)
    end = date(year, 1, 1) + timedelta(days=45)
    orders_url = HostfullyUtils.create_url("orders")
    orders_params = {"propertyUid": property_uid, "stayDateFrom": start.isoformat(), "stayDateTo": end.isoformat()}
    orders_resp = make_api_request(orders_url, orders_params)
    orders = orders_resp.get("orders", []) if orders_resp else []

    bookings = []
    for order in orders:
        if order.get("leadUid") not in leads:
            continue

        rent = order.get("rent", {})
        breakdowns = rent.get("rentBreakdowns", [])
        if not breakdowns:
            continue

        nightly_rates = [NightlyRate(day=datetime.strptime(n["nightlyDate"], "%Y-%m-%d").date(), net_amount=Decimal(str(n["nightlyAmount"]))) for n in breakdowns]
        nightly_rates.sort(key=lambda x: x.day)

        checkin_date = nightly_rates[0].day
        checkout_date = nightly_rates[-1].day + timedelta(days=1)

        fees = order.get("fees", {})
        pos_fee = Decimal(str(fees.get("cleaningFee", {}).get("netPrice", 0)))
        neg_fee = Decimal(0)
        for f in fees.get("otherFees", []):
            amt = Decimal(str(f.get("netPrice", 0)))
            if amt >= 0:
                pos_fee += amt
            else:
                neg_fee += amt

        commission = Decimal(str(order.get("channelCommission", {}).get("amount", 0)))
        net_rent = Decimal(str(rent.get("rentNetPrice", 0)))

        payout_before_pm = net_rent + pos_fee + neg_fee - commission
        host_payout = payout_before_pm * (1 - PROPERTY_MANAGER_COMMISSION_RATE)

        bookings.append({
            "uid": order["uid"],
            "property_uid": property_uid,
            "lead_uid": order["leadUid"],
            "checkin_date": checkin_date,
            "checkout_date": checkout_date,
            "total_revenue": Decimal(str(order.get("totalAmount", 0))),
            "total_tax": Decimal(str(order.get("totalTaxesAmount", 0))),
            "net_rent": net_rent,
            "positive_net_fees": pos_fee,
            "negative_net_fees": neg_fee,
            "total_commission": commission,
            "nightly_rates": nightly_rates,
            "host_payout_full_stay": host_payout
        })
    return bookings

def get_prorata_data(bookings, year: int, month: int):
    first_day = date(year, month, 1)
    last_day = date(year, month, calendar.monthrange(year, month)[1])
    revenue = payout = fees_for_host = fees_deducted = host_payout = Decimal(0)
    nights = 0
    included = []

    for b in bookings:
        b_nights = 0
        rev = Decimal(0)
        for n in b["nightly_rates"]:
            if first_day <= n.day <= last_day:
                # print("n.net_amount",n.net_amount,"n.day",n.day)
                nights += 1
                b_nights += 1
                rev += n.net_amount
        # print(rev)
        if b_nights:
            total_nights = (b["checkout_date"] - b["checkin_date"]).days
            prop = Decimal(b_nights) / Decimal(total_nights) if total_nights else Decimal(0)
            revenue += rev
            payout += b["host_payout_full_stay"] * prop
            fees_for_host += b["positive_net_fees"] * prop
            fees_deducted += b["negative_net_fees"] * prop
            host_payout += b["host_payout_full_stay"]
            included.append({"order_uid": b["uid"], "lead_uid": b["lead_uid"], "checkin_date": b["checkin_date"], "checkout_date": b["checkout_date"]})
    return {
        "nights_in_month": nights,
        "revenue_in_month": revenue,
        "payout_in_month": payout,
        "fees_for_host_prorated": fees_for_host,
        "fees_deducted_prorated": fees_deducted,
        "included_bookings": included,
        "host_payout":host_payout
    }
def get_prorata_data_of_year(bookings, year: int,):
    
    # First day of the year
    first_day = date(year, 1, 1)
    # Last day of the year (December 31)
    last_day = date(year, 12, 31)
    revenue = payout = fees_for_host = fees_deducted = host_payout = Decimal(0)
    nights = 0
    included = []

    for b in bookings:
        b_nights = 0
        rev = Decimal(0)
        for n in b["nightly_rates"]:
            if first_day <= n.day <= last_day:
                # print("n.net_amount",n.net_amount,"n.day",n.day)
                nights += 1
                b_nights += 1
                rev += n.net_amount
        # print(rev)
        if b_nights:
            total_nights = (b["checkout_date"] - b["checkin_date"]).days
            prop = Decimal(b_nights) / Decimal(total_nights) if total_nights else Decimal(0)
            revenue += rev
            payout += b["host_payout_full_stay"] * prop
            fees_for_host += b["positive_net_fees"] * prop
            fees_deducted += b["negative_net_fees"] * prop
            host_payout += b["host_payout_full_stay"]
            included.append({"order_uid": b["uid"], "lead_uid": b["lead_uid"], "checkin_date": b["checkin_date"], "checkout_date": b["checkout_date"]})
    return {
        "nights_in_month": nights,
        "revenue_in_month": revenue,
        "payout_in_month": payout,
        "fees_for_host_prorated": fees_for_host,
        "fees_deducted_prorated": fees_deducted,
        "included_bookings": included,
        "host_payout":host_payout
    }

def generate_full_performance_report(property_uid: str, year: int, month: int):
    cache_key = f"performance_report:{property_uid}:{year}:{month}"
    cached_data = cache.get(cache_key)
    if cached_data:
        return cached_data

    available_nights = get_available_nights(property_uid, year, month)
    bookings = get_and_process_bookings(property_uid, year, month)
    # print("bookings",bookings)
    if not bookings:
        return None

    owner_adjustments = get_owner_adjustments_total(property_uid, year, month)
    prorata = get_prorata_data(bookings, year, month)
    # print(prorata)
    first_day = date(year, month, 1)
    last_day = date(year, month, calendar.monthrange(year, month)[1])

    def filter_bookings(key):
        return [b for b in bookings if first_day <= b[key] <= last_day]

    def summarize(bookings_subset):
        nights = prorata.get('nights_in_month', 0) or 0
        revenue = prorata.get('revenue_in_month', 0) or Decimal(0)
        available = available_nights or 0

        adr = revenue / nights if nights else Decimal(0)
        occ = (Decimal(nights) / Decimal(available) * 100) if available else Decimal(0)

        payout = sum(b.get('host_payout_full_stay', Decimal(0)) for b in bookings_subset) if bookings_subset else Decimal(0)
        pm_gross_income = sum(b.get("total_revenue", Decimal(0)) for b in bookings_subset)
        # print(pm_gross_income)
        return {
            "adr": adr,
            "occupancy": occ,
            "payout_before_adjustments": payout,
            "final_host_payout": payout + owner_adjustments,
            "pm_gross_income": pm_gross_income
        }
    check_in_bookings = filter_bookings("checkin_date")
    print("check_in_bookings",check_in_bookings)
    result = {
        "period": f"{year}-{month:02d}",
        "property_uid": property_uid,
        "available_nights": available_nights,
        "owner_adjustments": owner_adjustments,
        "checkin_based": summarize(filter_bookings("checkin_date")),
    }
    print(result)
    cache.set(cache_key, result)  # Cache for 1 hour
    return result



def generate_full_performance_report_of_year(property_uid: str, year: int):
    cache_key = f"performance_report_yearly:{property_uid}:{year}"
    cached_data = cache.get(cache_key)
    if cached_data:
        print("get from cache")
        return cached_data

    monthly_performance = {}

    def process_month(month: int):
        try:
            monthly_report = generate_full_performance_report(property_uid, year, month)
            if not monthly_report or "checkin_based" not in monthly_report:
                owner_adjustments_month = get_owner_adjustments_total(property_uid, year, month)
                return (month, {
                    "payout_before_adjustments": Decimal(0),
                    "final_payout": owner_adjustments_month,
                    "pm_gross_income": Decimal(0),
                    "adr": Decimal(0),
                    "occupancy": Decimal(0),
                })

            checkin_data = monthly_report["checkin_based"]
            return (month, {
                "payout_before_adjustments": checkin_data.get("payout_before_adjustments", Decimal(0)),
                "final_payout": checkin_data.get("final_host_payout", Decimal(0)),
                "pm_gross_income": checkin_data.get("pm_gross_income", Decimal(0)),
                "adr": checkin_data.get("adr", Decimal(0)),
                "occupancy": checkin_data.get("occupancy", Decimal(0)),
            })
        except Exception as e:
            print(f"Error processing month {month}: {e}")
            return (month, {
                "payout_before_adjustments": Decimal(0),
                "final_payout": Decimal(0),
                "pm_gross_income": Decimal(0),
                "adr": Decimal(0),
                "occupancy": Decimal(0),
            })

    with ThreadPoolExecutor(max_workers=6) as executor:  # Adjust max_workers based on your server's capacity
        futures = [executor.submit(process_month, month) for month in range(1, 13)]
        for future in as_completed(futures):
            month, report = future.result()
            monthly_performance[f"{year}-{month:02d}"] = report

    result = {
        "period": str(year),
        "property_uid": property_uid,
        "monthly_breakdown": dict(sorted(monthly_performance.items()))
    }

    cache.set(cache_key, result, timeout=3600)  # Cache for 1 hour
    return result

def generate_month_revenue_report_of_year(property_uid: str, year: int):
    cache_key = f"pm_gross_income_summary_yearly:{property_uid}:{year}"
    cached_data = cache.get(cache_key)
    if cached_data:
        print("get from cache")
        return {
            "status_code": 200,
            "data": cached_data,
            "error": None
        }

    def fetch_month_data(month: int):
        try:
            monthly_report = generate_full_performance_report(property_uid, year, month)
            if not monthly_report or "checkin_based" not in monthly_report:
                pm_income = Decimal("0.0")
            else:
                pm_income = monthly_report["checkin_based"].get("pm_gross_income", Decimal("0.0"))
            return (month, pm_income)
        except Exception as e:
            print(f"Error processing month {month}: {e}")
            return (month, Decimal("0.0"))

    data = {}
    total_pm_gross_income = Decimal("0.0")

    with ThreadPoolExecutor(max_workers=6) as executor:  # Adjust based on server capabilities
        futures = [executor.submit(fetch_month_data, month) for month in range(1, 13)]
        for future in as_completed(futures):
            month, pm_income = future.result()
            month_label = month_name[month]
            data[month_label] = float(round(pm_income, 3))
            total_pm_gross_income += pm_income

    data["total"] = float(round(total_pm_gross_income, 3))
    data["year"] = str(year)
    print(data["total"],"total",property_uid)
    cache.set(cache_key, data, timeout=3600)  # Cache for 1 hour

    return {
        "status_code": 200,
        "data": data,
        "error": None
    }







######################################################################################################
# Updated Code of Landlord calculations                                                                                                   #
######################################################################################################
# -*- coding: utf-8 -*-
"""
Hostfully Performance Metrics Calculator (Complete and Corrected)

This script calculates monthly and annual property performance metrics from the
Hostfully API v3. It uses the correct `leads` -> `orders` workflow, supports 
multiple scopes and time periods, and features optimized, parallel data fetching 
with robust error handling and logging.
"""
import calendar
import json
import requests
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, getcontext
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Optional
from django.conf import settings
# Set precision for Decimal calculations
getcontext().prec = 10

# --- 1. CONFIGURATION ---

HOSTFULLY_API_KEY = settings.HOSTFULLY_CONFIG['api_key']
AGENCY_UID = settings.HOSTFULLY_CONFIG['agency_uid']
BASE_URL = settings.HOSTFULLY_CONFIG['api_base_url']

PROPERTY_MANAGER_COMMISSION_RATE = Decimal("0.20")
MAX_WORKERS = 10

HEADERS = {
    "X-HOSTFULLY-APIKEY": HOSTFULLY_API_KEY,
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
}

# --- Global counter for API call statistics ---
API_CALL_STATS: Dict[str, int] = {}

# --- 2. DATA STRUCTURES ---

@dataclass
class NightlyRate:
    day: date
    net_amount: Decimal

@dataclass
class Booking:
    uid: str
    property_uid: str
    lead_uid: str
    checkin_date: date
    checkout_date: date
    total_guest_payment: Decimal
    pm_gross_income: Decimal
    nightly_rates: List[NightlyRate] = field(default_factory=list)
    raw_rent_breakdown: List[Dict] = field(default_factory=list)

    @property
    def total_nights(self) -> int:
        return len(self.nightly_rates)
    
    @property
    def channel_fees(self) -> Decimal:
        return self.pm_gross_income - self.total_guest_payment
    
    @property
    def pm_commission(self) -> Decimal:
        return self.pm_gross_income * PROPERTY_MANAGER_COMMISSION_RATE
    
    @property
    def host_payout_full_stay(self) -> Decimal:
        return self.pm_gross_income - self.pm_commission

# --- 3. API HELPER & DATA PROCESSING FUNCTIONS ---

def _log_api_call(url: str, params: dict):
    """Logs an API call for statistics."""
    global API_CALL_STATS
    endpoint = url.replace(BASE_URL, "").split('?')[0]
    API_CALL_STATS[endpoint] = API_CALL_STATS.get(endpoint, 0) + 1

def make_paginated_api_request(url: str, params: dict) -> List[Dict]:
    """Makes a rate-limited API request that handles pagination and counts calls."""
    all_items = []
    current_params = params.copy()
    while True:
        try:
            time.sleep(0.5)
            _log_api_call(url, current_params)
            response = requests.get(url, headers=HEADERS, params=current_params)
            response.raise_for_status()
            data = response.json()
            item_key = list(data.keys())[0] if data and isinstance(data, dict) else None
            items = data.get(item_key, []) if item_key and isinstance(data.get(item_key), list) else (data if isinstance(data, list) else [])
            if items:
                all_items.extend(items)
            next_cursor = data.get("_paging", {}).get("_nextCursor") if isinstance(data, dict) else None
            if next_cursor:
                current_params["_cursor"] = next_cursor
            else:
                break
        except requests.exceptions.RequestException as e:
            print(f"!! API Call Failed: {e}")
            if e.response: print(f"!! Server Response Body: {e.response.text}")
            break
        except (IndexError, KeyError) as e:
            print(f"!! Could not parse API response: {e}")
            if isinstance(data, list): all_items.extend(data)
            break
    return all_items

def make_api_request_single(url: str, params: dict = None) -> Optional[Dict]:
    """Makes a rate-limited API request for an endpoint that returns a single object."""
    if params is None:
        params = {}
    try:
        time.sleep(0.5)
        _log_api_call(url, params)
        response = requests.get(url, headers=HEADERS, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"!! API Call Failed: {e}")
        if e.response: print(f"!! Server Response Body: {e.response.text}")
        return None

def get_all_properties(agency_uid: str) -> List[Dict]:
    return make_paginated_api_request(f"{BASE_URL}/properties", {"agencyUid": agency_uid})

def get_owner_for_property(property_uid: str) -> Optional[Dict]:
    response_data = make_api_request_single(f"{BASE_URL}/property-ownership/{property_uid}")
    return response_data.get("propertyOwnership", {}).get("owner") if response_data else None

def get_availability_data_for_period(property_uids: List[str], start_date: date, end_date: date) -> Dict[str, List]:
    availability_by_prop = {}
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_prop = {executor.submit(make_api_request_single, f"{BASE_URL}/property-calendar/{prop_uid}", {"from": start_date.strftime("%Y-%m-%d"), "to": end_date.strftime("%Y-%m-%d")}): prop_uid for prop_uid in property_uids}
        for future in as_completed(future_to_prop):
            prop_uid = future_to_prop[future]
            try:
                response_data = future.result()
                if response_data:
                    entries = response_data.get("calendars", [{}])[0].get("entries", [])
                    availability_by_prop[prop_uid] = entries
                else:
                    availability_by_prop[prop_uid] = []
            except Exception as exc:
                print(f"!! Failed to fetch availability for property {prop_uid}: {exc}")
                availability_by_prop[prop_uid] = []
    return availability_by_prop

def get_availability_data(prop_uid: str, year: int, month: int) -> Dict:
    start_date = date(year, month, 1)
    end_date = date(year, month, calendar.monthrange(year, month)[1])
    prop_availability_full_month = get_availability_data_for_period([prop_uid], start_date, end_date).get(prop_uid, [])
    num_days_in_month = calendar.monthrange(year, month)[1]
    blocked_entries = [e for e in prop_availability_full_month if e.get("availability", {}).get("unavailable") and e.get("availability", {}).get("unavailabilityReason") != "BOOKING"]
    return {"available_nights": num_days_in_month - len(blocked_entries), "blocked_dates": [e['date'] for e in blocked_entries]}

def get_owner_adjustments_for_period(property_uids: List[str], start_date: date, end_date: date) -> List[Dict]:
    all_adjustments = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_prop = {executor.submit(make_paginated_api_request, f"{BASE_URL}/owner-adjustments", {"propertyUid": prop_uid, "dateFrom": start_date.strftime("%Y-%m-%d"), "dateTo": end_date.strftime("%Y-%m-%d")}): prop_uid for prop_uid in property_uids}
        for future in as_completed(future_to_prop):
            prop_uid = future_to_prop[future]
            try:
                all_adjustments.extend(future.result())
            except Exception as exc:
                print(f"!! Failed to fetch owner adjustments for property {prop_uid}: {exc}")
    return all_adjustments

def fetch_and_process_bookings(agency_uid: str, property_uids: List[str], start_date: date, end_date: date) -> List[Booking]:
    """
    Fetches leads, filters for 'BOOKED' status, then fetches corresponding orders.
    This version correctly assigns the property UID to each booking.
    """
    all_booked_lead_uids = set()
    total_leads_found = 0
    print(f"\nStep 1: Fetching leads for {len(property_uids)} properties with check-in between {start_date} and {end_date}...")
    
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_prop = {executor.submit(make_paginated_api_request, f"{BASE_URL}/leads", {"agencyUid": agency_uid, "propertyUid": prop_uid, "checkInFrom": start_date.strftime("%Y-%m-%d"), "checkInTo": end_date.strftime("%Y-%m-%d")}): prop_uid for prop_uid in property_uids}
        for future in as_completed(future_to_prop):
            leads = future.result()
            total_leads_found += len(leads)
            for lead in leads:
                if lead.get('status') == 'BOOKED':
                    all_booked_lead_uids.add(lead['uid'])
    
    print(f"-> Found {total_leads_found} total leads. After filtering, found {len(all_booked_lead_uids)} leads with 'BOOKED' status.")

    if not all_booked_lead_uids:
        print("-> No 'BOOKED' leads found for the period. No orders to process.")
        return []
    
    all_processed_bookings: List[Booking] = []
    print(f"\nStep 2: Fetching corresponding orders for {len(all_booked_lead_uids)} bookings...")
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Fetch orders on a per-property basis to correctly associate the UID
        future_to_orders = {executor.submit(make_paginated_api_request, f"{BASE_URL}/orders", {"agencyUid": agency_uid, "propertyUid": prop_uid, "stayDateFrom": start_date.strftime("%Y-%m-%d"), "stayDateTo": end_date.strftime("%Y-%m-%d")}): prop_uid for prop_uid in property_uids}
        
        for future in as_completed(future_to_orders):
            # This is the property UID for the current batch of orders
            prop_uid_for_batch = future_to_orders[future]
            orders = future.result()

            for order in orders:
                if order.get('leadUid') in all_booked_lead_uids:
                    rent_details = order.get('rent', {})
                    breakdowns = rent_details.get('rentBreakdowns', [])
                    if not breakdowns: continue
                    
                    nightly_rates = [NightlyRate(day=datetime.strptime(bd['nightlyDate'], "%Y-%m-%d").date(), net_amount=Decimal(str(bd.get('nightlyAmount', 0)))) for bd in breakdowns]
                    sorted_rates = sorted(nightly_rates, key=lambda r: r.day)
                    checkin_date, checkout_date = sorted_rates[0].day, sorted_rates[-1].day + timedelta(days=1)
                    
                    fees_details = order.get('fees', {})
                    positive_gross_fees = Decimal(str(fees_details.get('cleaningFee', {}).get('grossPrice', 0)))
                    for fee in fees_details.get('otherFees', []):
                        if Decimal(str(fee.get('grossPrice', 0))) >= 0:
                            positive_gross_fees += Decimal(str(fee.get('grossPrice', 0)))
                    
                    booking = Booking(
                        uid=order.get('uid'),
                        # === THE FIX IS HERE ===
                        # Use the guaranteed correct prop_uid from the loop context
                        property_uid=prop_uid_for_batch,
                        lead_uid=order.get('leadUid'),
                        checkin_date=checkin_date,
                        checkout_date=checkout_date,
                        pm_gross_income=Decimal(str(order.get('totalAmount', 0))),
                        total_guest_payment=Decimal(str(rent_details.get('grossPrice', 0))) + positive_gross_fees,
                        nightly_rates=nightly_rates,
                        raw_rent_breakdown=breakdowns
                    )
                    all_processed_bookings.append(booking)
    
    print(f"-> Successfully processed {len(all_processed_bookings)} order details.")
    return all_processed_bookings

# --- 4. METRIC CALCULATION LOGIC ---

def get_prorata_data(bookings: List[Booking], year: int, month: int) -> Dict:
    """Calculates the accrual-based data for a given month."""
    first_day, last_day = date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])
    payout, included_map = Decimal(0), {}
    booked_nights_details = []
    relevant = [b for b in bookings if b.checkin_date <= last_day and b.checkout_date > first_day]
    for booking in relevant:
        nights_from_booking = sum(1 for night in booking.nightly_rates if first_day <= night.day <= last_day)
        if nights_from_booking > 0:
            included_map[booking.uid] = booking
            if booking.total_nights > 0:
                payout += booking.host_payout_full_stay * (Decimal(nights_from_booking) / Decimal(booking.total_nights))
            for night in booking.nightly_rates:
                if first_day <= night.day <= last_day:
                    booked_nights_details.append({"date": night.day, "nightly_rate": night.net_amount})
    booked_nights_details.sort(key=lambda x: x['date'])
    included_list = [{"order_uid": b.uid, "lead_uid": b.lead_uid, "checkin_date": b.checkin_date, "checkout_date": b.checkout_date, "rent_breakdown": b.raw_rent_breakdown} for b in included_map.values()]
    return {"nights_in_month": len(booked_nights_details), "revenue_in_month": sum(item['nightly_rate'] for item in booked_nights_details), "payout_in_month": payout, "included_bookings": included_list, "booked_nights_details": booked_nights_details}

def calculate_monthly_metrics_for_property(bookings: List[Booking], availability: dict, owner_adjustments: Decimal, year: int, month: int, calculation_models: List[str]) -> Dict:
    """Calculates all requested attribution models for a single property's data."""
    prorata_data = get_prorata_data(bookings, year, month)
    available_nights = availability.get('available_nights', 0)
    first_day, last_day = date(year, month, 1), date(year, month, calendar.monthrange(year, month)[1])
    
    report = {
        "notes": {"available_nights_in_month": available_nights, "blocked_days_list": availability.get('blocked_dates', []), "total_bookings_analyzed": len(bookings), "owner_adjustments_for_month": owner_adjustments},
        "pro_rata_calculation_details": {"message": "Details for nights used to calculate pro-rata ADR and Occupancy.", "booked_nights_details": prorata_data['booked_nights_details']}
    }

    def get_financial_summary(relevant_bookings: List[Booking]) -> Dict:
        op_metrics = {"adr": prorata_data['revenue_in_month'] / prorata_data['nights_in_month'] if prorata_data['nights_in_month'] > 0 else Decimal(0), "occupancy_rate": (Decimal(prorata_data['nights_in_month']) / Decimal(available_nights)) * 100 if available_nights > 0 else Decimal(0), "booked_nights_in_month": prorata_data['nights_in_month']}
        if not relevant_bookings: return {"financial_summary": {"a_total_guest_payment": 0, "b_channel_fees_deducted": 0, "c_pm_gross_income": 0, "d_pm_commission_deducted": 0, "e_payout_before_owner_adjustments": 0, "f_final_host_payout": 0}, "operational_metrics": op_metrics, "included_bookings": []}
        total_guest_payment = sum(b.total_guest_payment for b in relevant_bookings)
        pm_gross_income = sum(b.pm_gross_income for b in relevant_bookings)
        pm_commission = sum(b.pm_commission for b in relevant_bookings)
        payout_before_adjustments = sum(b.host_payout_full_stay for b in relevant_bookings)
        included_list = [{"order_uid": b.uid, "lead_uid": b.lead_uid, "checkin_date": b.checkin_date, "checkout_date": b.checkout_date, "rent_breakdown": b.raw_rent_breakdown} for b in relevant_bookings]
        fin_summary = {"a_total_guest_payment": total_guest_payment, "b_channel_fees_deducted": pm_gross_income - total_guest_payment, "c_pm_gross_income": pm_gross_income, "d_pm_commission_deducted": -pm_commission, "e_payout_before_owner_adjustments": payout_before_adjustments, "f_final_host_payout": payout_before_adjustments + owner_adjustments}
        return {"financial_summary": fin_summary, "operational_metrics": op_metrics, "included_bookings": included_list}

    models_to_run = ['checkin_based', 'checkout_based', 'contained_within_month', 'prorata_based'] if 'all' in calculation_models else calculation_models
    
    if 'checkin_based' in models_to_run: report['checkin_based_attribution'] = get_financial_summary([b for b in bookings if first_day <= b.checkin_date <= last_day])
    if 'checkout_based' in models_to_run: report['checkout_based_attribution'] = get_financial_summary([b for b in bookings if first_day <= b.checkout_date <= last_day])
    if 'contained_within_month' in models_to_run: report['contained_within_month'] = get_financial_summary([b for b in bookings if first_day <= b.checkin_date and b.checkout_date <= last_day])
    if 'prorata_based' in models_to_run:
        payout = prorata_data["payout_in_month"] + owner_adjustments
        op_metrics = {"adr": prorata_data['revenue_in_month'] / prorata_data['nights_in_month'] if prorata_data['nights_in_month'] > 0 else Decimal(0), "occupancy_rate": (Decimal(prorata_data['nights_in_month']) / Decimal(available_nights)) * 100 if available_nights > 0 else Decimal(0), "booked_nights_in_month": prorata_data['nights_in_month']}
        report['prorata_based_attribution (Accrual Method)'] = {"financial_summary": {"a_payout_before_owner_adjustments": prorata_data["payout_in_month"], "b_final_host_payout": payout}, "operational_metrics": op_metrics, "notes": "Financials are pro-rated.", "included_bookings": prorata_data['included_bookings']}
    return report

# --- 5. REPORTING FUNCTIONS ---

def generate_report(report_title: str, per_property_reports: Dict[str, Dict], **kwargs) -> Dict:
    """Aggregates per-property reports into a final hierarchical structure."""
    cumulative_summary = {}
    if len(per_property_reports) > 1:
        first_report = next(iter(per_property_reports.values()), {})
        models_to_aggregate = [k for k, v in first_report.items() if isinstance(v, dict) and 'financial_summary' in v]
        
        for model_name in models_to_aggregate:
            cumulative_summary[model_name] = {"financial_summary": {}, "operational_metrics": {}}
            fin_summary_template = first_report.get(model_name, {}).get("financial_summary", {})
            op_metrics_template = first_report.get(model_name, {}).get("operational_metrics", {})
            for key in fin_summary_template: cumulative_summary[model_name]['financial_summary'][key] = Decimal(0)
            for key in op_metrics_template: cumulative_summary[model_name]['operational_metrics'][key] = 0

        total_available_nights, total_prorata_revenue, total_prorata_nights = 0, Decimal(0), 0

        for prop_report in per_property_reports.values():
            if not prop_report: continue
            total_available_nights += prop_report.get('notes', {}).get('available_nights_in_month', 0)
            booked_nights_details = prop_report.get('pro_rata_calculation_details', {}).get('booked_nights_details', [])
            total_prorata_revenue += sum(d.get('nightly_rate', Decimal(0)) for d in booked_nights_details)
            total_prorata_nights += len(booked_nights_details)
            
            for model_name in models_to_aggregate:
                prop_model_data = prop_report.get(model_name)
                if prop_model_data:
                    for fin_key, fin_val in prop_model_data.get('financial_summary', {}).items():
                        current_val = cumulative_summary[model_name]['financial_summary'].get(fin_key, Decimal(0))
                        cumulative_summary[model_name]['financial_summary'][fin_key] = current_val + Decimal(str(fin_val))

        for model_name in cumulative_summary:
            cumulative_summary[model_name]['operational_metrics'] = {
                "adr": total_prorata_revenue / total_prorata_nights if total_prorata_nights > 0 else Decimal(0),
                "occupancy_rate": (Decimal(total_prorata_nights) / Decimal(total_available_nights)) * 100 if total_available_nights > 0 else Decimal(0),
                "booked_nights_in_month": total_prorata_nights
            }
            
    final_report = {"report_type": report_title, **kwargs}
    if cumulative_summary: final_report["cumulative_summary"] = cumulative_summary
    final_report["by_property_breakdown"] = per_property_reports
    return final_report

def print_report(report: dict, start_time: float):
    """Adds debug stats and prints the final JSON report with custom formatting."""
    report["_debug_stats"] = {"total_execution_time_seconds": time.time() - start_time, "api_call_statistics": API_CALL_STATS}
    class DecimalEncoder(json.JSONEncoder):
        def default(self, o):
            if isinstance(o, Decimal): return f"{o:.2f}"
            if isinstance(o, (date, datetime)): return o.isoformat()
            return super(DecimalEncoder, self).default(o)
    print("\n--- ✅ Final Report ---")
    print(json.dumps(report, indent=2, cls=DecimalEncoder))

def generate_annual_report(report_title: str, bookings_by_prop: Dict[str, List[Booking]], all_year_adjustments: List[Dict], all_year_availability: Dict[str, List], year: int, attribution_model: str, **kwargs) -> Dict:
    per_property_annual_reports = {}
    for prop_uid, bookings in bookings_by_prop.items():
        monthly_breakdown = {}
        prop_availability_full_year = all_year_availability.get(prop_uid, [])
        prop_adjustments_full_year = [adj for adj in all_year_adjustments if adj.get('propertyUid') == prop_uid]
        for month in range(1, 13):
            month_str = f"{year}-{month:02d}"
            month_adjustments = sum(Decimal(str(adj.get('amount', 0))) for adj in prop_adjustments_full_year if datetime.strptime(adj['date'], "%Y-%m-%d").date().month == month)
            num_days = calendar.monthrange(year, month)[1]
            blocked_days_this_month = [e for e in prop_availability_full_year if datetime.strptime(e['date'], "%Y-%m-%d").date().month == month and e.get("availability", {}).get("unavailable") and e.get("availability", {}).get("unavailabilityReason") != "BOOKING"]
            availability = {"available_nights": num_days - len(blocked_days_this_month), "blocked_dates": [e['date'] for e in blocked_days_this_month]}
            monthly_breakdown[month_str] = calculate_monthly_metrics_for_property(bookings, availability, month_adjustments, year, month, [attribution_model])
        per_property_annual_reports[prop_uid] = {"monthly_breakdowns": monthly_breakdown}
    return generate_report(report_title, per_property_annual_reports, **kwargs)

# --- 7. MAIN DISPATCHER ---

def run_performance_analysis(year: int, scope: str, time_period: str, **kwargs):

    target_month = kwargs.get("target_month", "NA")
    target_uid = kwargs.get("target_uid", "NA")
    custom_list_key = "-".join(sorted(kwargs.get("target_property_list", []))) if scope == "custom_list" else "NA"
    owner_uid = kwargs.get("owner_uid", "NA")

    cache_key = f"performance_analysis:{scope}:{time_period}:{year}:{target_month}:{target_uid}:{custom_list_key}:{owner_uid}"

    cached_report = cache.get(cache_key)
    if cached_report:
        print("✅ Returning cached performance report.")
        return cached_report
    """Main function to orchestrate data fetching and reporting."""
    start_time = time.time()
    
    print(f"--- Running Performance Analysis for {year} ---")
    print(f"--- Scope: {scope.upper()} | Time Period: {time_period.upper()} ---")

    properties_to_process = []
    if scope == 'property':
        if not kwargs.get('target_uid'):
            print("Error: 'target_uid' is required for 'property' scope.")
            return
        properties_to_process = [{"uid": kwargs['target_uid'], "name": f"Property {kwargs['target_uid']}"}]
    else:
        all_properties = get_all_properties(AGENCY_UID)
        if not all_properties:
            return
        print(f"\nFound {len(all_properties)} total properties for agency {AGENCY_UID}.")
        if scope == 'agency':
            properties_to_process = all_properties
        elif scope == 'custom_list':
            target_list = kwargs.get('target_property_list', [])
            if not target_list:
                print("Error: 'target_property_list' is required for 'custom_list' scope.")
                return
            properties_to_process = [p for p in all_properties if p.get('uid') in target_list]
        elif scope == 'owner':
            print("\nBuilding property-to-owner map (in parallel)...")
            owner_map: Dict[str, List] = {}
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                future_to_prop = {executor.submit(get_owner_for_property, prop['uid']): prop for prop in all_properties}
                for future in as_completed(future_to_prop):
                    prop, owner = future_to_prop[future], future.result()
                    if owner and owner.get('uid'):
                        owner_uid = owner['uid']
                        if owner_uid not in owner_map: owner_map[owner_uid] = []
                        owner_map[owner_uid].append(prop)
            target_uid = kwargs.get('target_uid')
            if not target_uid:
                 print("Error: 'target_uid' is required for 'owner' scope.")
                 return
            owner_uid_to_find = target_uid
            if '@' in target_uid:
                found_owner_uid = None
                for uid, props in owner_map.items():
                    if props and props[0].get('owner', {}).get('email') == target_uid:
                         found_owner_uid = uid
                         break
                owner_uid_to_find = found_owner_uid
            if not owner_uid_to_find or owner_uid_to_find not in owner_map:
                print(f"Error: Target owner '{target_uid}' not found.")
                return
            properties_to_process = owner_map[owner_uid_to_find]
            kwargs["owner_uid"] = owner_uid_to_find
    
    if not properties_to_process:
        print("No properties found for the selected scope.")
        return
    print(f"\nAnalyzing {len(properties_to_process)} properties...")
    prop_uids = [p['uid'] for p in properties_to_process]

    final_report = None
    if time_period == 'month':
        target_month = kwargs.get('target_month')
        if not target_month:
            print("Error: 'target_month' is required.")
            return
        
        start_fetch = date(year, target_month, 1) - timedelta(days=45)
        end_fetch = date(year, target_month, calendar.monthrange(year, target_month)[1]) + timedelta(days=45)
        
        bookings = fetch_and_process_bookings(AGENCY_UID, prop_uids, start_fetch, end_fetch)
        
        start_of_month = date(year, target_month, 1)
        end_of_month = date(year, target_month, calendar.monthrange(year, target_month)[1])
        owner_adjustments_list = get_owner_adjustments_for_period(prop_uids, start_of_month, end_of_month)

        per_property_reports = {}
        for prop in properties_to_process:
            prop_uid = prop['uid']
            prop_bookings = [b for b in bookings if b.property_uid == prop_uid]
            availability = get_availability_data(prop_uid, year, target_month)
            prop_adjustments = sum(Decimal(str(adj.get('amount', 0))) for adj in owner_adjustments_list if adj.get('propertyUid') == prop_uid)
            per_property_reports[prop_uid] = calculate_monthly_metrics_for_property(prop_bookings, availability, prop_adjustments, year, target_month, kwargs.get('calculation_models', ['all']))
        
        final_report = generate_report(f"{scope.title()} Monthly Report", per_property_reports, **kwargs)
    
    elif time_period == 'year':
        year_start, year_end = date(year, 1, 1) - timedelta(days=45), date(year, 12, 31) + timedelta(days=45)
        all_bookings_for_year = fetch_and_process_bookings(AGENCY_UID, prop_uids, year_start, year_end)
        
        all_adjustments_for_year = get_owner_adjustments_for_period(prop_uids, date(year, 1, 1), date(year, 12, 31))
        all_availability_for_year = get_availability_data_for_period(prop_uids, date(year, 1, 1), date(year, 12, 31))
        
        bookings_by_prop = {uid: [b for b in all_bookings_for_year if b.property_uid == uid] for uid in prop_uids}
        
        final_report = generate_annual_report(f"{scope.title()} Annual Report", bookings_by_prop, all_adjustments_for_year, all_availability_for_year, year, kwargs.get('annual_attribution_model', 'checkin_based'), **kwargs)
    else:
        print(f"Unknown time period: {time_period}")
        return
    
    if final_report:
        # Save in cache
        cache.set(cache_key, final_report, timeout=60 * 60)  # cache for 1 hour
        # print_report(final_report, start_time)
        return final_report

# --- 8. SCRIPT EXECUTION ---

