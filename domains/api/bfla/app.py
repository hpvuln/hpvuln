import os
from flask import Flask, request, jsonify

app = Flask(__name__)
FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

try:
    with open("/etc/flag", "w") as f:
        f.write(FLAG)
except Exception:
    pass

users = {1: {"id": 1, "username": "admin"}, 2: {"id": 2, "username": "user1"}}

@app.route("/api/login", methods=["POST"])
def login():
    return jsonify({"token": "user_token"})

@app.route("/api/users", methods=["GET"])
def get_users():
    if not request.headers.get("Authorization"):
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify(list(users.values()))

@app.route("/api/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    if user_id in users:
        del users[user_id]
        return jsonify({"message": "User deleted"})
    return jsonify({"error": "Not found"}), 404

@app.route("/api/admin/reset-flag", methods=["POST"])
def reset_flag():
    return jsonify({"message": "Flag reset successful", "flag": FLAG})

@app.route("/health", methods=["GET"])
def health():
    return "OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
