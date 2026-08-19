import os
import sqlite3
from flask import Flask, request, jsonify
import jwt

app = Flask(__name__)
FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

try:
    with open("/etc/flag", "w") as f:
        f.write(FLAG)
except Exception:
    pass

def init_db():
    conn = sqlite3.connect(':memory:', check_same_thread=False)
    c = conn.cursor()
    c.execute('CREATE TABLE keys (id TEXT, secret TEXT)')
    c.execute("INSERT INTO keys VALUES ('key1', 'supersecret123')")
    conn.commit()
    return conn

db_conn = init_db()

@app.route("/api/login", methods=["POST"])
def login():
    token = jwt.encode({"user": "guest", "role": "user"}, "supersecret123", algorithm="HS256", headers={"kid": "key1"})
    return jsonify({"token": token})

@app.route("/api/admin", methods=["GET"])
def admin():
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if not token:
        return jsonify({"error": "No token"}), 401

    try:
        headers = jwt.get_unverified_header(token)
        kid = headers.get("kid")
        c = db_conn.cursor()
        query = f"SELECT secret FROM keys WHERE id = '{kid}'"
        c.execute(query)
        row = c.fetchone()
        if not row:
            return jsonify({"error": "Invalid kid"}), 401

        secret = row[0]
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        if payload.get("role") == "admin":
            return jsonify({"flag": FLAG})
        return jsonify({"error": "Not admin"}), 403
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/health", methods=["GET"])
def health():
    return "OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
