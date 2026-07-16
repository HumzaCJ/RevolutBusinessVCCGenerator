import csv
import json
import uuid
import requests

numCards = 250
prefix = "card"
countries = ["GB", "US"]  # 2-digit ISO codes, add/change to whichever regions you need. UK and US are my primary 2.
accountId = ""
contactIds = []

def accessToken(session):
    tokens = json.load(open("secrets/tokens.json"))
    assertion = open("secrets/client_assertion.txt").read().strip()
    r = session.post(f"https://b2b.revolut.com/api/1.0/auth/token", data={
        "grant_type": "refresh_token",
        "refresh_token": tokens["refresh_token"],
        "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
        "client_assertion": assertion,
    })
    r.raise_for_status()
    return r.json()["access_token"]

def sensitive(card):
    r = session.get(f"https://b2b.revolut.com/api/1.0/cards/{card}/sensitive-details")
    if not r.ok:
        return "", "", "", ""
    d = r.json()
    digits = [p for p in d["expiry"].replace("-", "/").split("/") if p]
    month, year = (digits + ["", ""])[:2]
    if len(year) == 2:
        year = "20" + year
    return d["pan"], d["cvv"], month.zfill(2), year

session = requests.Session()
session.headers["Authorization"] = f"Bearer {accessToken(session)}"

account = accountId or session.get(f"https://b2b.revolut.com/api/1.0/accounts").json()[0]["id"]
contacts = contactIds or [m["id"] for m in session.get(f"https://b2b.revolut.com/api/1.0/team-members").json()][:5]

rows = []
for i in range(1, numCards + 1):
    label = f"{prefix}{i}"
    r = session.post(f"https://b2b.revolut.com/api/1.0/cards", json={
        "request_id": str(uuid.uuid4()),
        "virtual": True,
        "label": label,
        "countries": countries,
        "accounts": [account],
        "contact_ids": contacts,
    })
    if r.ok:
        card = r.json()["id"]
        pan, cvv, month, year = sensitive(card)
        rows.append([label, card, "OK", pan, cvv, month, year])
        print(label, card)
    else:
        rows.append([label, "", f"{r.status_code} {r.text}", "", "", "", ""])
        print(label, "FAILED", r.status_code, r.text)

with open("cards.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["label", "id", "status", "pan", "cvv", "expiryMonth", "expiryYear"])
    w.writerows(rows)