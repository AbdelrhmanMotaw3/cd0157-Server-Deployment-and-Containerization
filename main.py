"""Simple JWT demonstration API for the Udacity EKS project."""
import datetime
import os

import jwt
from flask import Flask, jsonify, request

APP = Flask(__name__)
APP.logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))


def _secret():
    secret = APP.config.get("JWT_SECRET") or os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET must be configured")
    return secret


@APP.route("/", methods=["GET", "POST"])
def health():
    return jsonify("Healthy")


@APP.post("/auth")
def auth():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message="JSON object required"), 400
    for name in ("email", "password"):
        if not isinstance(data.get(name), str) or not data[name].strip():
            return jsonify(message=f"Missing or invalid parameter: {name}"), 400
    # This project is a token demonstration, not a credential-verification service.
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {"email": data["email"], "nbf": now,
               "exp": now + datetime.timedelta(weeks=2)}
    return jsonify(token=jwt.encode(payload, _secret(), algorithm="HS256"))


@APP.get("/contents")
def contents():
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        return jsonify(message="Bearer token required"), 401
    try:
        claims = jwt.decode(token, _secret(), algorithms=["HS256"],
                            options={"require": ["email", "nbf", "exp"]})
    except jwt.InvalidTokenError:
        return jsonify(message="Invalid or expired token"), 401
    return jsonify(email=claims["email"], nbf=claims["nbf"], exp=claims["exp"])


if __name__ == "__main__":
    APP.run(host="127.0.0.1", port=8080)
