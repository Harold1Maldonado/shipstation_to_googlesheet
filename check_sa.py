import os
import json
from dotenv import load_dotenv

load_dotenv()

p = os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]
print("Using:", p)

with open(p, "r", encoding="utf-8") as f:
    data = json.load(f)

print("type:", data.get("type"))
print("client_email ok:", bool(data.get("client_email")))
print("token_uri ok:", bool(data.get("token_uri")))
