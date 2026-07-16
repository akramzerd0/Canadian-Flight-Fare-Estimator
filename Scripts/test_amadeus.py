import os
import requests
from dotenv import load_dotenv

load_dotenv()
CLIENT_ID = os.getenv("AMADEUS_CLIENT_ID")
CLIENT_SECRET = os.getenv("AMADEUS_CLIENT_SECRET")

def get_token():
    url = "https://test.api.amadeus.com/v1/security/oauth2/token"
    data = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET
    }
    r = requests.post(url, data=data, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]

def get_offers(token):
    url = "https://test.api.amadeus.com/v2/shopping/flight-offers"
    params = {
        "originLocationCode": "YOW",       # Ottawa
        "destinationLocationCode": "YYZ",  # Toronto
        "departureDate": "2026-03-10",
        "adults": 1,
        "currencyCode": "CAD",
        "max": 5
    }
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(url, params=params, headers=headers, timeout=30)
    print("Status:", r.status_code)
    print(r.json())
    r.raise_for_status()
    return r.json()

if __name__ == "__main__":
    token = get_token()
    data = get_offers(token)
    # Quick check: print first offer price if exists
    offers = data.get("data", [])
    if offers:
        print("First offer total price:", offers[0]["price"]["total"], data.get("meta", {}).get("currency", ""))
    else:
        print("No offers returned for this query (try a different date/route).")