import os
from flask import Flask, request, jsonify

app = Flask(__name__)
FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

try:
    with open("/etc/flag", "w") as f:
        f.write(FLAG)
except Exception:
    pass

class User:
    def __init__(self, username="", email="", password="", role="user", isAdmin=False, **kwargs):
        self.username = username
        self.email = email
        self.password = password
        self.role = role
        self.isAdmin = isAdmin
        for k, v in kwargs.items():
            setattr(self, k, v)

    def to_dict(self):
        return {"username": self.username, "email": self.email, "role": self.role, "isAdmin": self.isAdmin}

current_user = None

@app.route("/api/users/register", methods=["POST"])
def register():
    global current_user
    data = request.json
    current_user = User(**data)
    return jsonify({"message": "Registered", "user": current_user.to_dict()})

@app.route("/api/profile", methods=["GET"])
def profile():
    if current_user:
        return jsonify(current_user.to_dict())
    return jsonify({"error": "Not logged in"}), 401

@app.route("/api/flag", methods=["GET"])
def get_flag():
    if current_user and getattr(current_user, 'isAdmin', False):
        return jsonify({"flag": FLAG})
    return jsonify({"error": "Forbidden"}), 403

@app.route("/health", methods=["GET"])
def health():
    return "OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
