import base64
import json
import os
import subprocess
import sys
import time
import requests

def encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def make_certificate():
    os.makedirs("secrets", exist_ok=True)
    os.system("openssl genrsa -out secrets/privatecert.pem 2048")
    os.system("openssl req -new -x509 -key secrets/privatecert.pem "
              "-out secrets/publiccert.cer -days 1825 -subj /CN=revolut")
    print(open("secrets/publiccert.cer").read())


def make_jwt(client_id, iss="127.0.0.1", days=90):
    header = encode(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    payload = encode(json.dumps({
        "iss": iss,
        "sub": client_id,
        "aud": "https://revolut.com",
        "exp": int(time.time()) + int(days) * 86400,
    }).encode())
    body = header + b"." + payload
    p = subprocess.Popen(
        ["openssl", "dgst", "-sha256", "-sign", "secrets/privatecert.pem"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    signature = p.communicate(body)[0]
    open("secrets/client_assertion.txt", "wb").write(body + b"." + encode(signature))


def get_token(code):
    r = requests.post("https://b2b.revolut.com/api/1.0" + "/auth/token", data={
        "grant_type": "authorization_code",
        "code": code,
        "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
        "client_assertion": open("secrets/client_assertion.txt").read().strip(),
    })
    open("secrets/tokens.json", "w").write(r.text)


def session():
    refresh = json.load(open("secrets/tokens.json"))["refresh_token"]
    r = requests.post("https://b2b.revolut.com/api/1.0" + "/auth/token", data={
        "grant_type": "refresh_token",
        "refresh_token": refresh,
        "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
        "client_assertion": open("secrets/client_assertion.txt").read().strip(),
    })
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + r.json()["access_token"]
    return s


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "cert":
        make_certificate()
    elif action == "jwt":
        make_jwt(*sys.argv[2:])
    elif action == "token":
        get_token(sys.argv[2])