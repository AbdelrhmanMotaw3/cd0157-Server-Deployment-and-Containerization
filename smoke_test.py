"""Exercise the actual HTTP endpoints of a running local/Docker/EKS instance."""
import argparse
import json
import urllib.request
import urllib.error

def call(base, path, method="GET", data=None, token=None):
    headers = {}
    if data is not None:
        headers["Content-Type"] = "application/json"
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(base + path, method=method,
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as response:
        return response.code, json.load(response)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url", help="Base URL, e.g. http://localhost:8080")
    args = parser.parse_args()
    base = args.url.rstrip("/")
    assert call(base, "/") == (200, "Healthy")
    print("PASS GET / -> 200 Healthy")
    email = "smoke@example.com"
    status, body = call(base, "/auth", "POST", {"email": email, "password": "demo-only"})
    assert status == 200 and isinstance(body.get("token"), str)
    print("PASS POST /auth -> 200 JWT returned (token redacted)")
    status, claims = call(base, "/contents", token=body["token"])
    assert status == 200 and claims["email"] == email and claims["exp"] > claims["nbf"]
    print("PASS GET /contents -> 200 expected email and time claims")
    assert call(base, "/contents")[0] == 401
    print("PASS GET /contents without token -> 401")
    assert call(base, "/contents", token="invalid")[0] == 401
    print("PASS GET /contents with invalid token -> 401")

if __name__ == "__main__":
    main()
