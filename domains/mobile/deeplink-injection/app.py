import os
import urllib.parse
from flask import Flask, request, jsonify, redirect

app = Flask(__name__)
FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

try:
    with open("/etc/flag", "w") as f:
        f.write(FLAG)
except Exception:
    pass

@app.route("/deeplink", methods=["GET"])
def deeplink():
    target = request.args.get("url")
    if target:
        return redirect(target)
    return "Welcome to Mobile App Deep Link Handler"

@app.route("/api/admin", methods=["GET"])
def admin():
    return jsonify({"message": "Admin area", "flag": FLAG})

@app.route("/health", methods=["GET"])
def health():
    return "OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
