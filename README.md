# Revolut Business VCC Generator
Since Revolut lowered their card creation limits, I open sourced my code for generating virtual cards. Handy for resellers, business owners, or anyone who wants more privacy when paying online. It uses the official Revolut Business API, wrapped in two small Python scripts. 

## Files
- **auth.py** — handles the certificate, JWT, tokens and session. `cardGen.py`
  imports its `session()` to make authenticated requests.
- **cardGen.py** — creates the cards and exports them to `cards.csv`.
- *You'll need to make a blank folder in your directory called `secrets`*. 

## How it works
The Business API uses a certificate + JWT OAuth flow:
1. Generate an RSA key pair and upload the public certificate in the Revolut
   portal to get a **ClientID**.
2. Sign a JWT (the "client assertion") with your private key.
3. Consent to the app in the portal to get a short-lived authorization code.
4. Exchange that code for an **access token** (40-min) and a **refresh token**.

`auth.py` covers steps 1–4. Then `cardGen.py` calls `session()`, which uses the
refresh token to mint a fresh access token each run and issues the cards. Cards
are created as **company cards** (via `contact_ids`) so they're owned by the
business and skip a single member's per-interval limit. For each card it grabs
the PAN, CVV and expiry and writes a row to `cards.csv`.

## Requirements
- Python 3.8+ and `openssl`
- `pip install -r requirements.txt`
- A Revolut Business account with API access
- Permissions: **Manage Integrations**, **Manage API**, **View Business**
- The `READ_SENSITIVE_CARD_DATA` scope

## Setup
Generate the key pair and print the public certificate:
```bash
python auth.py cert
```

Upload it in the Revolut app under *Settings → APIs → Business API → Add API certificate*. Set a redirect URI you control (e.g. `http://127.0.0.1:5500/`), copy the **ClientID**, and add your IP to the whitelist if your scope needs it.

Sign the JWT (the `iss` domain must match your redirect URI's domain):
```bash
python auth.py jwt <clientId> 127.0.0.1 90
```
Consent in the portal (*Enable access → Authorise*), adding the scopes to the consent URL so sensitive export works:

```
...&response_type=code&scope=READ,WRITE,READ_SENSITIVE_CARD_DATA
```

You'll be redirected to `...?code=...` (valid 2 minutes). Exchange it for tokens:
```bash
python auth.py token <authorizationCode>
```

## Run
Edit the settings at the top of `cardGen.py`:
```python
num_cards = 250
prefix = "card"          # cards are labelled card1..cardXYZ
countries = ["GB", "US"] # 2-digit ISO codes
account_id = ""          # blank = first account
contact_ids = []         # blank = up to 5 of your team members
```

Then:
```bash
python cardGen.py
```

## Notes
- Card creation isn't available in sandbox (auth and reads are). Point the `API`
  constant in `auth.py` at `https://sandbox-b2b.revolut.com/api/1.0` to test.
- Error `3351` means you hit the per-interval limit, and you'll need to wait or ask Revolut to remove the limitation for it.

## Security
- Everything in `secrets/` is git-ignored. 
- `cards.csv` holds full PANs and CVVs — treat it as a secret and delete it when
  done. It's git-ignored too.

## License
MIT — see [LICENSE](LICENSE).

## Notice:
I am not affiliated with Revolut. This runs against production and has real time impacts and effects, so use this at your own risk.
