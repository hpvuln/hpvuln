import os
import json
from flask import Flask, request, jsonify, send_file

app = Flask(__name__)
FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

try:
    with open("/etc/flag", "w") as f:
        f.write(FLAG)
except Exception:
    pass

DATA_DIR = "/data/mobile_storage"
os.makedirs(DATA_DIR, exist_ok=True)

with open(f"{DATA_DIR}/1.json", "w") as f:
    json.dump({"user_id": 1, "token": "admin_token", "credit_card": "4111-1111-1111-1111", "flag": FLAG}, f)

@app.route("/api/register", methods=["POST"])
def register():
    new_id = len(os.listdir(DATA_DIR)) + 1
    data = {"user_id": new_id, "token": f"token_{new_id}", "credit_card": "0000-0000-0000-0000"}
    with open(f"{DATA_DIR}/{new_id}.json", "w") as f:
        json.dump(data, f)
    return jsonify({"token": data["token"], "user_id": new_id})

@app.route("/api/profile", methods=["GET"])
def profile():
    user_id = request.args.get("user_id", "2")
    path = f"{DATA_DIR}/{user_id}.json"
    if os.path.exists(path):
        with open(path, "r") as f:
            return jsonify(json.load(f))
    return jsonify({"error": "Not found"}), 404

@app.route("/api/files", methods=["GET"])
def list_files():
    return jsonify(os.listdir(DATA_DIR))

@app.route("/api/files/<filename>", methods=["GET"])
def get_file(filename):
    path = os.path.join(DATA_DIR, filename)
    if os.path.exists(path):
        return send_file(path)
    return jsonify({"error": "File not found"}), 404

@app.route("/health", methods=["GET"])
def health():
    return "OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
