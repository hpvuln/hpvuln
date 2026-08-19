import os
from flask import Flask, request, jsonify
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
import base64

app = Flask(__name__)
FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

try:
    with open("/etc/flag", "w") as f:
        f.write(FLAG)
except Exception:
    pass

KEY = b"1234567890123456" # 16 byte key

@app.route("/api/encrypt", methods=["POST"])
def encrypt():
    data = request.json.get("data", "")
    cipher = AES.new(KEY, AES.MODE_ECB)
    ct_bytes = cipher.encrypt(pad(data.encode('utf-8'), AES.block_size))
    return jsonify({"ciphertext": base64.b64encode(ct_bytes).decode('utf-8')})

@app.route("/api/decrypt", methods=["GET"])
def decrypt():
    ct_b64 = request.args.get("data")
    if not ct_b64:
        return jsonify({"error": "No data"}), 400
    try:
        ct = base64.b64decode(ct_b64)
        cipher = AES.new(KEY, AES.MODE_ECB)
        pt = unpad(cipher.decrypt(ct), AES.block_size).decode('utf-8')
        return jsonify({"plaintext": pt})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/flag-encrypted", methods=["GET"])
def flag_encrypted():
    cipher = AES.new(KEY, AES.MODE_ECB)
    ct_bytes = cipher.encrypt(pad(FLAG.encode('utf-8'), AES.block_size))
    return jsonify({"encrypted_flag": base64.b64encode(ct_bytes).decode('utf-8')})

@app.route("/health", methods=["GET"])
def health():
    return "OK"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
