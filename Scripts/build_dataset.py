import os
import time
import random
import re
import requests
import pandas as pd
from datetime import date, timedelta
from dotenv import load_dotenv

# ---------------- CONFIG ----------------
TARGET_ROWS = 10_000
OUT_FILE = "canadian_flights_dataset_10k.csv"

# Test file (exactly 2000 rows, sampled from the final dataset)
TEST_ROWS = 2000
TEST_FILE = "canadian_flights_test_2k.csv"
TEST_RANDOM_SEED = 42

# How often to write progress to disk (in rows)
SAVE_EVERY = 500

# API endpoints
TOKEN_URL = "https://test.api.amadeus.com/v1/security/oauth2/token"
OFFERS_URL = "https://test.api.amadeus.com/v2/shopping/flight-offers"

# Slow down requests to avoid rate limits / timeouts
BASE_SLEEP_SECONDS = 1.0

# Number of offers to request per query (Amadeus may return fewer)
MAX_OFFERS_PER_QUERY = 50

# Date range size
DAYS = 120  # increase if you can’t reach 10k on first run


# ---------------- LOOKUPS (expand anytime) ----------------
AIRLINE_MAP = {
    "AC": "Air Canada",
    "WS": "WestJet",
    "PD": "Porter Airlines",
    "TS": "Air Transat",
    "WG": "Sunwing Airlines",
    "F8": "Flair Airlines",
}

AIRPORT_MAP = {
    "YOW": "Ottawa",
    "YYZ": "Toronto",
    "YUL": "Montreal",
    "YVR": "Vancouver",
    "YYC": "Calgary",
    "YHZ": "Halifax",
    "YEG": "Edmonton",
    "YWG": "Winnipeg",
}

# More routes = more rows
ROUTES = [
    ("YOW","YYZ"),
    ("YOW","YUL"),
    ("YOW","YYC"),
    ("YOW","YVR"),
    ("YUL","YYZ"),
    ("YUL","YYC"),
    ("YUL","YVR"),
    ("YYZ","YVR"),
    ("YYZ","YYC"),
    ("YYZ","YHZ"),
    ("YYC","YVR"),
    ("YYC","YHZ"),
    ("YHZ","YYZ"),
    ("YHZ","YVR"),
]


# ---------------- ENV ----------------
load_dotenv()
CLIENT_ID = os.getenv("AMADEUS_CLIENT_ID")
CLIENT_SECRET = os.getenv("AMADEUS_CLIENT_SECRET")

if not CLIENT_ID or not CLIENT_SECRET:
    raise ValueError("Missing AMADEUS_CLIENT_ID or AMADEUS_CLIENT_SECRET in .env")


# ---------------- FORMATTERS ----------------
def parse_dt(x: str):
    """Robust datetime parser (handles ISO + '12:04:00 AM' format)."""
    return pd.to_datetime(x, errors="coerce")

def duration_pt_to_hm(pt: str) -> str:
    """PT2H50M -> '2h 50m' """
    if not pt or not isinstance(pt, str):
        return ""
    h = 0
    m = 0
    mh = re.search(r"(\d+)H", pt)
    mm = re.search(r"(\d+)M", pt)
    if mh:
        h = int(mh.group(1))
    if mm:
        m = int(mm.group(1))
    if h and m:
        return f"{h}h {m}m"
    if h:
        return f"{h}h"
    return f"{m}m"

def fmt_dep_time(dep_raw: str) -> str:
    dt = parse_dt(dep_raw)
    return "" if pd.isna(dt) else dt.strftime("%H:%M")

def fmt_arrival_time(dep_raw: str, arr_raw: str) -> str:
    dep = parse_dt(dep_raw)
    arr = parse_dt(arr_raw)
    if pd.isna(arr):
        return ""
    t = arr.strftime("%H:%M")
    if (not pd.isna(dep)) and (arr.date() != dep.date()):
        return f"{t} {arr.strftime('%d %b')}"  # e.g. "01:10 22 Mar"
    return t

def stops_text(n: int) -> str:
    if n is None:
        return ""
    n = int(n)
    if n == 0:
        return "non-stop"
    if n == 1:
        return "1 stop"
    return f"{n} stops"


# ---------------- API ----------------
def get_token() -> str:
    r = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "client_credentials",
            "client_id": CLIENT_ID.strip(),
            "client_secret": CLIENT_SECRET.strip(),
        },
        timeout=60,
    )
    if r.status_code != 200:
        try:
            print("Token error:", r.json())
        except Exception:
            print("Token error text:", r.text[:300])
    r.raise_for_status()
    return r.json()["access_token"]

def fetch_offers(token: str, origin: str, dest: str, dep_date: str, max_retries: int = 5):
    params = {
        "originLocationCode": origin,
        "destinationLocationCode": dest,
        "departureDate": dep_date,
        "adults": 1,
        "currencyCode": "CAD",
        "max": MAX_OFFERS_PER_QUERY,
    }
    headers = {"Authorization": f"Bearer {token}"}

    for attempt in range(1, max_retries + 1):
        try:
            r = requests.get(OFFERS_URL, params=params, headers=headers, timeout=90)
            if r.status_code == 401:
                return "REFRESH_TOKEN"
            if r.status_code != 200:
                print(f"[{origin}->{dest} {dep_date}] HTTP {r.status_code}")
                return []
            return r.json().get("data", [])

        except requests.exceptions.ReadTimeout:
            wait = (2 ** attempt) + random.random()
            print(f"[{origin}->{dest} {dep_date}] timeout… retry {attempt}/{max_retries} in {wait:.1f}s")
            time.sleep(wait)

        except requests.exceptions.RequestException as e:
            print(f"[{origin}->{dest} {dep_date}] request error: {e}")
            return []

    print(f"[{origin}->{dest} {dep_date}] failed after retries")
    return []


# ---------------- TRANSFORM ----------------
def offers_to_rows(offers, origin_code: str, dest_code: str, dep_date: str):
    rows = []

    for off in offers:
        itineraries = off.get("itineraries", [])
        if not itineraries:
            continue

        itin = itineraries[0]
        segments = itin.get("segments", [])
        if not segments:
            continue

        route_points = [segments[0]["departure"]["iataCode"]]
        for seg in segments:
            route_points.append(seg["arrival"]["iataCode"])
        route_str = " -> ".join(route_points)

        dep_raw = segments[0]["departure"]["at"]
        arr_raw = segments[-1]["arrival"]["at"]

        total_stops_num = max(len(segments) - 1, 0)

        try:
            price_total = float(off["price"]["total"])
        except Exception:
            continue

        carrier_code = segments[0].get("carrierCode", "")
        airline_name = AIRLINE_MAP.get(carrier_code, carrier_code)

        duration_raw = itin.get("duration", "")

        source_name = AIRPORT_MAP.get(origin_code, origin_code)
        dest_name = AIRPORT_MAP.get(dest_code, dest_code)

        rows.append({
            "Airline": airline_name,
            "Date_of_Journey": dep_date,
            "Source": source_name,
            "Destination": dest_name,
            "Route": route_str,
            "Dep_Time": fmt_dep_time(dep_raw),
            "Arrival_Time": fmt_arrival_time(dep_raw, arr_raw),
            "Duration": duration_pt_to_hm(duration_raw),
            "Total_Stops": stops_text(total_stops_num),
            "Additional_Info": "No info",
            "Price": price_total,

            "Airline_Code": carrier_code,
            "Source_Code": origin_code,
            "Destination_Code": dest_code,
        })

    return rows


# ---------------- MAIN ----------------
def main():
    print("Starting dataset build...")
    print("Target rows:", TARGET_ROWS)

    token = get_token()

    start = date(2026, 3, 1)
    all_rows = []

    # If file already exists, resume (optional)
    if os.path.exists(OUT_FILE):
        try:
            existing = pd.read_csv(OUT_FILE)
            all_rows = existing.to_dict("records")
            print(f"Resuming from existing file: {len(all_rows)} rows loaded")
        except Exception:
            print("Existing file found but couldn't load it. Starting fresh...")

    df_existing = pd.DataFrame(all_rows) if all_rows else pd.DataFrame()
    seen_keys = set()
    if not df_existing.empty:
        for _, r in df_existing.iterrows():
            key = (r.get("Airline_Code"), r.get("Source_Code"), r.get("Destination_Code"),
                   r.get("Date_of_Journey"), r.get("Dep_Time"), r.get("Arrival_Time"), r.get("Price"))
            seen_keys.add(key)

    total_collected = len(all_rows)
    last_saved_at = total_collected

    for i in range(DAYS):
        dep_date = (start + timedelta(days=i)).isoformat()

        for origin, dest in ROUTES:
            print(f"Fetching {origin}->{dest} on {dep_date} | current={total_collected}")

            offers = fetch_offers(token, origin, dest, dep_date)
            if offers == "REFRESH_TOKEN":
                print("Refreshing token...")
                token = get_token()
                offers = fetch_offers(token, origin, dest, dep_date)

            new_rows = offers_to_rows(offers, origin, dest, dep_date)

            # Deduplicate on the fly
            for r in new_rows:
                key = (r["Airline_Code"], r["Source_Code"], r["Destination_Code"],
                       r["Date_of_Journey"], r["Dep_Time"], r["Arrival_Time"], r["Price"])
                if key not in seen_keys:
                    seen_keys.add(key)
                    all_rows.append(r)
                    total_collected += 1

                if total_collected >= TARGET_ROWS:
                    break

            # Save progress every SAVE_EVERY new rows
            if total_collected - last_saved_at >= SAVE_EVERY:
                pd.DataFrame(all_rows).to_csv(OUT_FILE, index=False, encoding="utf-8-sig")
                last_saved_at = total_collected
                print(f"✅ Saved progress: {total_collected} rows → {OUT_FILE}")

            if total_collected >= TARGET_ROWS:
                break

            time.sleep(BASE_SLEEP_SECONDS + random.random() * 0.3)

        if total_collected >= TARGET_ROWS:
            break

    # Final save (10k)
    df = pd.DataFrame(all_rows)
    df.to_csv(OUT_FILE, index=False, encoding="utf-8-sig")
    print("DONE")
    print("Final rows:", len(df))
    print("Saved file:", OUT_FILE)
    print(df.head())

    # ---------------- CREATE TEST DATASET (2000 rows) ----------------
    print("\nCreating test dataset (2000 rows)...")

    df_full = pd.read_csv(OUT_FILE)

    if len(df_full) < TEST_ROWS:
        print(f"⚠️ Warning: dataset has only {len(df_full)} rows (< {TEST_ROWS}). Using full dataset as test.")
        df_test = df_full.copy()
    else:
        df_test = df_full.sample(n=TEST_ROWS, random_state=TEST_RANDOM_SEED).reset_index(drop=True)

    df_test.to_csv(TEST_FILE, index=False, encoding="utf-8-sig")

    print(f"✅ Test dataset created: {TEST_FILE}")
    print("Test rows:", len(df_test))
    print(df_test.head())


if __name__ == "__main__":
    main()