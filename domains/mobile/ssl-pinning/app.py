import os
import base64
import json
from flask import Flask, request, jsonify

app = Flask(__name__)
FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

try:
    with open("/etc/flag", "w") as f:
        f.write(FLAG)
except Exception:
    pass

@app.route("/api/login", methods=["POST"])
def login():
    return jsonify({"token": "jwt_token_here"})

@app.route("/api/sensitive", methods=["GET"])
def sensitive():
    data = {"secret_message": "Classified data", "flag": FLAG}
    encoded = base64.b64encode(json.dumps(data).encode()).decode()
    return jsonify({"encrypted_data": encoded})

@app.route("/api/certificate-info", methods=["GET"])
def cert_info():
    return jsonify({"issuer": "HPVuln CA", "pinned": True})

@app.route("/health", methods=["GET"])
def health():
    return "OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
