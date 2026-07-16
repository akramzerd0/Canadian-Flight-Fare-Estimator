import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("AVIATIONSTACK_API_KEY")

url = "http://api.aviationstack.com/v1/flights"
params = {"access_key": API_KEY, "limit": 5}

r = requests.get(url, params=params, timeout=30)
print("Status:", r.status_code)
print(r.json())