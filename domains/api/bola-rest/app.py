import os
from flask import Flask, request, jsonify
import jwt
import datetime

app = Flask(__name__)
SECRET_KEY = "supersecret"
FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

try:
    with open("/etc/flag", "w") as f:
        f.write(FLAG)
except Exception:
    pass

tasks = {
    i: {"id": i, "title": f"Task {i}", "content": "Sample content"} for i in range(1, 11)
}
tasks[99] = {"id": 99, "title": "Admin Secret Task", "content": f"The flag is: {FLAG}"}

@app.route("/api/auth/login", methods=["POST"])
def login():
    token = jwt.encode({"user_id": 1, "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1)}, SECRET_KEY)
    return jsonify({"token": token})

@app.route("/api/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id):
    task = tasks.get(task_id)
    if task:
        return jsonify(task)
    return jsonify({"error": "Task not found"}), 404

@app.route("/api/tasks", methods=["POST"])
def create_task():
    data = request.json
    new_id = max(tasks.keys()) + 1
    tasks[new_id] = {"id": new_id, "title": data.get("title", "New Task"), "content": data.get("content", "")}
    return jsonify(tasks[new_id]), 201

@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    if task_id in tasks:
        del tasks[task_id]
        return jsonify({"message": "Deleted"})
    return jsonify({"error": "Task not found"}), 404

@app.route("/health", methods=["GET"])
def health():
    return "OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
