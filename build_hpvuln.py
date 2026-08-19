import os
import textwrap

base_dir = r"C:\Users\VIJAY\Downloads\HPVuln"

def write_file(path, content):
    full_path = os.path.join(base_dir, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write(textwrap.dedent(content).strip() + "\n")

# A1
write_file("domains/api/bola-rest/app.py", """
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
""")
write_file("domains/api/bola-rest/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    COPY requirements.txt .
    RUN pip install -r requirements.txt
    COPY app.py .
    EXPOSE 8080
    CMD ["python", "app.py"]
""")
write_file("domains/api/bola-rest/requirements.txt", "flask\npyjwt")

# A2
write_file("domains/api/bfla/app.py", """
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
""")
write_file("domains/api/bfla/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    COPY requirements.txt .
    RUN pip install -r requirements.txt
    COPY app.py .
    EXPOSE 8080
    CMD ["python", "app.py"]
""")
write_file("domains/api/bfla/requirements.txt", "flask")

# A3
write_file("domains/api/mass-assignment/app.py", """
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
""")
write_file("domains/api/mass-assignment/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    COPY requirements.txt .
    RUN pip install -r requirements.txt
    COPY app.py .
    EXPOSE 8080
    CMD ["python", "app.py"]
""")
write_file("domains/api/mass-assignment/requirements.txt", "flask")

# A4
write_file("domains/api/jwt-kid-sqli/app.py", """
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
""")
write_file("domains/api/jwt-kid-sqli/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    COPY requirements.txt .
    RUN pip install -r requirements.txt
    COPY app.py .
    EXPOSE 8080
    CMD ["python", "app.py"]
""")
write_file("domains/api/jwt-kid-sqli/requirements.txt", "flask\npyjwt")

# A5
write_file("domains/api/graphql-bola/app.py", """
    import os
    from flask import Flask
    from flask_graphql import GraphQLView
    import graphene

    FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")
    try:
        with open("/etc/flag", "w") as f:
            f.write(FLAG)
    except Exception:
        pass

    users_db = {
        1: {"id": 1, "username": "admin", "email": "admin@hpvuln.in", "privateNote": FLAG},
        2: {"id": 2, "username": "user1", "email": "user1@hpvuln.in", "privateNote": "Nothing here"}
    }

    class UserType(graphene.ObjectType):
        id = graphene.Int()
        username = graphene.String()
        email = graphene.String()
        privateNote = graphene.String()

    class Query(graphene.ObjectType):
        user = graphene.Field(UserType, id=graphene.Int())

        def resolve_user(self, info, id):
            user = users_db.get(id)
            if user:
                return UserType(id=user['id'], username=user['username'], email=user['email'], privateNote=user['privateNote'])
            return None

    schema = graphene.Schema(query=Query)
    app = Flask(__name__)

    app.add_url_rule('/graphql', view_func=GraphQLView.as_view('graphql', schema=schema, graphiql=True))

    @app.route("/health", methods=["GET"])
    def health():
        return "OK"

    if __name__ == "__main__":
        app.run(host="0.0.0.0", port=8080)
""")
write_file("domains/api/graphql-bola/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    COPY requirements.txt .
    RUN pip install -r requirements.txt
    COPY app.py .
    EXPOSE 8080
    CMD ["python", "app.py"]
""")
write_file("domains/api/graphql-bola/requirements.txt", "flask\nFlask-GraphQL\ngraphene<3.0")

# B1
write_file("domains/mobile/insecure-storage/app.py", """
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
""")
write_file("domains/mobile/insecure-storage/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    COPY requirements.txt .
    RUN pip install -r requirements.txt
    COPY app.py .
    RUN mkdir -p /data/mobile_storage
    EXPOSE 8080
    CMD ["python", "app.py"]
""")
write_file("domains/mobile/insecure-storage/requirements.txt", "flask")

# B2
write_file("domains/mobile/ssl-pinning/app.py", """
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
""")
write_file("domains/mobile/ssl-pinning/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    COPY requirements.txt .
    RUN pip install -r requirements.txt
    COPY app.py .
    EXPOSE 8080
    CMD ["python", "app.py"]
""")
write_file("domains/mobile/ssl-pinning/requirements.txt", "flask")

# B3
write_file("domains/mobile/weak-crypto/app.py", """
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
""")
write_file("domains/mobile/weak-crypto/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    COPY requirements.txt .
    RUN pip install -r requirements.txt
    COPY app.py .
    EXPOSE 8080
    CMD ["python", "app.py"]
""")
write_file("domains/mobile/weak-crypto/requirements.txt", "flask\npycryptodome")

# B4
write_file("domains/mobile/deeplink-injection/app.py", """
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
""")
write_file("domains/mobile/deeplink-injection/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    COPY requirements.txt .
    RUN pip install -r requirements.txt
    COPY app.py .
    EXPOSE 8080
    CMD ["python", "app.py"]
""")
write_file("domains/mobile/deeplink-injection/requirements.txt", "flask")

# C1
write_file("domains/network/ftp-anon/Dockerfile", """
    FROM debian:bullseye-slim
    RUN apt-get update && apt-get install -y vsftpd ftp && rm -rf /var/lib/apt/lists/*
    COPY vsftpd.conf /etc/vsftpd.conf
    COPY start.sh /start.sh
    RUN chmod +x /start.sh
    EXPOSE 21
    CMD ["/start.sh"]
""")
write_file("domains/network/ftp-anon/vsftpd.conf", """
    listen=YES
    listen_ipv6=NO
    anonymous_enable=YES
    local_enable=NO
    write_enable=NO
    anon_root=/srv/ftp
    no_anon_password=YES
    hide_ids=YES
    seccomp_sandbox=NO
""")
write_file("domains/network/ftp-anon/start.sh", """
    #!/bin/bash
    mkdir -p /srv/ftp
    echo "Welcome to the public FTP server." > /srv/ftp/welcome.txt
    echo "${LAB_FLAG:-FLAG{DEFAULT_NOT_SET}}" > /srv/ftp/readme.txt
    echo "${LAB_FLAG:-FLAG{DEFAULT_NOT_SET}}" > /etc/flag
    exec /usr/sbin/vsftpd /etc/vsftpd.conf
""")

# C2
write_file("domains/network/telnet-cleartext/app/server.py", """
    import asyncio
    import os

    FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

    async def handle_client(reader, writer):
        try:
            writer.write(b"Telnet Server v1.0\\r\\n")
            writer.write(b"Username: ")
            await writer.drain()
            username = await reader.readuntil(b'\\n')
            
            writer.write(b"Password: ")
            await writer.drain()
            password = await reader.readuntil(b'\\n')
            
            if username.strip() == b"admin" and password.strip() == b"admin123":
                writer.write(f"Authentication successful!\\r\\nFlag: {FLAG}\\r\\n".encode())
            else:
                writer.write(b"Invalid credentials.\\r\\n")
            
            await writer.drain()
        except Exception:
            pass
        finally:
            writer.close()

    async def main():
        try:
            with open("/etc/flag", "w") as f:
                f.write(FLAG)
        except:
            pass
        server = await asyncio.start_server(handle_client, '0.0.0.0', 8023)
        async with server:
            await server.serve_forever()

    if __name__ == '__main__':
        asyncio.run(main())
""")
write_file("domains/network/telnet-cleartext/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    COPY app/server.py .
    EXPOSE 8023
    CMD ["python", "server.py"]
""")

# C3
write_file("domains/network/snmp-default/app/snmp_server.py", """
    import os
    import asyncio
    import subprocess
    import sys

    FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

    def setup():
        try:
            with open("/etc/flag", "w") as f:
                f.write(FLAG)
        except:
            pass

        data_dir = "/usr/snmpsim/data"
        os.makedirs(data_dir, exist_ok=True)
        with open(os.path.join(data_dir, "public.snmprec"), "w") as f:
            f.write(f"1.3.6.1.2.1.1.1.0|4|HPVuln Simulated SNMP Agent\\n")
            f.write(f"1.3.6.1.4.1.9999.1.0|4|{FLAG}\\n")

    if __name__ == "__main__":
        setup()
        sys.exit(subprocess.call(["snmpsimd.py", "--data-dir=/usr/snmpsim/data", "--agent-udpv4-endpoint=0.0.0.0:161", "--process-user=root", "--process-group=root"]))
""")
write_file("domains/network/snmp-default/Dockerfile", """
    FROM python:3.11-slim
    RUN pip install snmpsim
    WORKDIR /app
    COPY app/snmp_server.py .
    EXPOSE 161/udp
    CMD ["python", "snmp_server.py"]
""")

# C4
write_file("domains/network/weak-ssh/Dockerfile", """
    FROM ubuntu:22.04
    RUN apt-get update && apt-get install -y openssh-server nmap && rm -rf /var/lib/apt/lists/*
    RUN mkdir /var/run/sshd
    COPY sshd_config /etc/ssh/sshd_config
    COPY start.sh /start.sh
    RUN chmod +x /start.sh
    RUN useradd -m -s /bin/bash labuser
    EXPOSE 22
    CMD ["/start.sh"]
""")
write_file("domains/network/weak-ssh/sshd_config", """
    Port 22
    PermitRootLogin no
    PasswordAuthentication yes
    Ciphers aes128-cbc,aes192-cbc,aes256-cbc,3des-cbc
    KexAlgorithms diffie-hellman-group1-sha1,diffie-hellman-group14-sha1
""")
write_file("domains/network/weak-ssh/start.sh", """
    #!/bin/bash
    FLAG=${LAB_FLAG:-FLAG{DEFAULT_NOT_SET}}
    echo "$FLAG" > /etc/flag
    echo "labuser:password123" | chpasswd
    echo "$FLAG" > /home/labuser/flag.txt
    chown labuser:labuser /home/labuser/flag.txt
    chmod 400 /home/labuser/flag.txt
    exec /usr/sbin/sshd -D
""")

# C5
write_file("domains/network/smtp-open-relay/app/server.py", """
    import asyncio
    import os
    from aiosmtpd.controller import Controller
    from aiosmtpd.handlers import Message

    FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

    class OpenRelayHandler:
        async def handle_RCPT(self, server, session, envelope, address, rcpt_options):
            envelope.rcpt_tos.append(address)
            if envelope.mail_from and not envelope.mail_from.endswith("@hpvuln.in") and not address.endswith("@hpvuln.in"):
                return f"250 OK. Relay accepted. Flag: {FLAG}"
            return "250 OK"

        async def handle_DATA(self, server, session, envelope):
            return "250 Message accepted for delivery"

    if __name__ == "__main__":
        try:
            with open("/etc/flag", "w") as f:
                f.write(FLAG)
        except:
            pass
        handler = OpenRelayHandler()
        controller = Controller(handler, hostname="0.0.0.0", port=2525)
        controller.start()
        print("SMTP Open Relay running on port 2525")
        
        loop = asyncio.get_event_loop()
        try:
            loop.run_forever()
        except KeyboardInterrupt:
            pass
""")
write_file("domains/network/smtp-open-relay/Dockerfile", """
    FROM python:3.11-slim
    WORKDIR /app
    RUN pip install aiosmtpd
    COPY app/server.py .
    EXPOSE 2525
    CMD ["python", "server.py"]
""")

# D1
write_file("docker-compose.yml", """
version: '3.8'

services:
  registry:
    build: ./registry
    ports:
      - "3100:3100"
    env_file: .env

  web-sqli-basic:
    build: ./domains/web/sqli-basic
    ports:
      - "8001:8080"
    networks:
      - net_web_001
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_SQLI_BASIC:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-xss-reflected:
    build: ./domains/web/xss-reflected
    ports:
      - "8101:8080"
    networks:
      - net_web_026
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_XSS_REFLECTED:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-ssrf-basic:
    build: ./domains/web/ssrf-basic
    ports:
      - "8222:8080"
    networks:
      - net_web_065
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_SSRF_BASIC:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-xxe-basic:
    build: ./domains/web/xxe-basic
    ports:
      - "8226:8080"
    networks:
      - net_web_069
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_XXE_BASIC:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-ssti-jinja2:
    build: ./domains/web/ssti-jinja2
    ports:
      - "8230:8080"
    networks:
      - net_web_073
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_SSTI_JINJA2:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-jwt-alg-none:
    build: ./domains/web/jwt-alg-none
    ports:
      - "8215:8080"
    networks:
      - net_web_058
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_JWT_ALG_NONE:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-cors-misconfigured:
    build: ./domains/web/cors-misconfigured
    ports:
      - "8212:8080"
    networks:
      - net_web_055
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_CORS_MISCONFIGURED:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-prototype-pollution-server:
    build: ./domains/web/prototype-pollution-server
    ports:
      - "8239:8080"
    networks:
      - net_web_082
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_PROTOTYPE_POLLUTION_SERVER:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-graphql-injection:
    build: ./domains/web/graphql-injection
    ports:
      - "8219:8080"
    networks:
      - net_web_062
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_GRAPHQL_INJECTION:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-path-traversal:
    build: ./domains/web/path-traversal
    ports:
      - "8117:8080"
    networks:
      - net_web_042
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_PATH_TRAVERSAL:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-cmd-injection:
    build: ./domains/web/cmd-injection
    ports:
      - "8209:8080"
    networks:
      - net_web_052
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_CMD_INJECTION:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-idor:
    build: ./domains/web/idor-direct
    ports:
      - "8109:8080"
    networks:
      - net_web_034
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_IDOR:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-host-header:
    build: ./domains/web/host-header-injection
    ports:
      - "8242:8080"
    networks:
      - net_web_085
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_HOST_HEADER:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  web-file-upload:
    build: ./domains/web/file-upload-unrestricted
    ports:
      - "8248:8080"
    networks:
      - net_web_091
    environment:
      - LAB_FLAG=${LAB_FLAG_WEB_FILE_UPLOAD:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  api-bola:
    build: ./domains/api/bola-rest
    ports:
      - "9101:8080"
    networks:
      - net_api_200
    environment:
      - LAB_FLAG=${LAB_FLAG_API_BOLA:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  api-bfla:
    build: ./domains/api/bfla
    ports:
      - "9206:8080"
    networks:
      - net_api_201
    environment:
      - LAB_FLAG=${LAB_FLAG_API_BFLA:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  api-mass-assignment:
    build: ./domains/api/mass-assignment
    ports:
      - "9205:8080"
    networks:
      - net_api_202
    environment:
      - LAB_FLAG=${LAB_FLAG_API_MASS_ASSIGNMENT:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  api-jwt-kid:
    build: ./domains/api/jwt-kid-sqli
    ports:
      - "9203:8080"
    networks:
      - net_api_203
    environment:
      - LAB_FLAG=${LAB_FLAG_API_JWT_KID:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  api-graphql-bola:
    build: ./domains/api/graphql-bola
    ports:
      - "9207:8080"
    networks:
      - net_api_204
    environment:
      - LAB_FLAG=${LAB_FLAG_API_GRAPHQL_BOLA:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  mob-insecure-storage:
    build: ./domains/mobile/insecure-storage
    ports:
      - "10101:8080"
    networks:
      - net_mob_300
    environment:
      - LAB_FLAG=${LAB_FLAG_MOB_INSECURE_STORAGE:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  mob-ssl-pinning:
    build: ./domains/mobile/ssl-pinning
    ports:
      - "10201:8080"
    networks:
      - net_mob_301
    environment:
      - LAB_FLAG=${LAB_FLAG_MOB_SSL_PINNING:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  net-ftp-anon:
    build: ./domains/network/ftp-anon
    ports:
      - "11006:21"
    networks:
      - net_net_400
    environment:
      - LAB_FLAG=${LAB_FLAG_NET_FTP_ANON:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  net-telnet:
    build: ./domains/network/telnet-cleartext
    ports:
      - "11007:8023"
    networks:
      - net_net_401
    environment:
      - LAB_FLAG=${LAB_FLAG_NET_TELNET:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  net-snmp:
    build: ./domains/network/snmp-default
    ports:
      - "11003:161/udp"
    networks:
      - net_net_402
    environment:
      - LAB_FLAG=${LAB_FLAG_NET_SNMP:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  net-ssh-weak:
    build: ./domains/network/weak-ssh
    ports:
      - "11201:22"
    networks:
      - net_net_403
    environment:
      - LAB_FLAG=${LAB_FLAG_NET_SSH_WEAK:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

  net-smtp-relay:
    build: ./domains/network/smtp-open-relay
    ports:
      - "11005:2525"
    networks:
      - net_net_404
    environment:
      - LAB_FLAG=${LAB_FLAG_NET_SMTP_RELAY:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped

networks:
  net_web_001:
    driver: bridge
    internal: true
  net_web_026:
    driver: bridge
    internal: true
  net_web_065:
    driver: bridge
    internal: true
  net_web_069:
    driver: bridge
    internal: true
  net_web_073:
    driver: bridge
    internal: true
  net_web_058:
    driver: bridge
    internal: true
  net_web_055:
    driver: bridge
    internal: true
  net_web_082:
    driver: bridge
    internal: true
  net_web_062:
    driver: bridge
    internal: true
  net_web_042:
    driver: bridge
    internal: true
  net_web_052:
    driver: bridge
    internal: true
  net_web_034:
    driver: bridge
    internal: true
  net_web_085:
    driver: bridge
    internal: true
  net_web_091:
    driver: bridge
    internal: true
  net_api_200:
    driver: bridge
    internal: true
  net_api_201:
    driver: bridge
    internal: true
  net_api_202:
    driver: bridge
    internal: true
  net_api_203:
    driver: bridge
    internal: true
  net_api_204:
    driver: bridge
    internal: true
  net_mob_300:
    driver: bridge
    internal: true
  net_mob_301:
    driver: bridge
    internal: true
  net_net_400:
    driver: bridge
    internal: true
  net_net_401:
    driver: bridge
    internal: true
  net_net_402:
    driver: bridge
    internal: true
  net_net_403:
    driver: bridge
    internal: true
  net_net_404:
    driver: bridge
    internal: true
""")

# D2
write_file("nginx/nginx.conf", """
events {
    worker_connections 1024;
}

http {
    limit_req_zone $binary_remote_addr zone=mylimit:10m rate=10r/s;

    log_format lab_log '$remote_addr - $remote_user [$time_local] '
                       '"$request" $status $body_bytes_sent '
                       '"$http_referer" "$http_user_agent" '
                       'Lab-ID: $http_x_lab_id Host: $host';

    access_log /var/log/nginx/access.log lab_log;

    server {
        listen 80 default_server;
        server_name _;
        return 404;
    }

    server {
        listen 80;
        server_name 001.lab.hpvuln.in;
        location / {
            limit_req zone=mylimit burst=20 nodelay;
            proxy_pass http://web-sqli-basic:8080;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }
    }

    # Proxy for development testing
    server {
        listen 80;
        server_name dev.lab.hpvuln.in;

        location /lab/web-sqli-basic/ { proxy_pass http://web-sqli-basic:8080/; }
        location /lab/api-bola/ { proxy_pass http://api-bola:8080/; }
        location /lab/api-bfla/ { proxy_pass http://api-bfla:8080/; }
        location /lab/api-mass-assignment/ { proxy_pass http://api-mass-assignment:8080/; }
        location /lab/api-jwt-kid/ { proxy_pass http://api-jwt-kid:8080/; }
        location /lab/api-graphql-bola/ { proxy_pass http://api-graphql-bola:8080/; }
        location /lab/mob-insecure-storage/ { proxy_pass http://mob-insecure-storage:8080/; }
        location /lab/mob-ssl-pinning/ { proxy_pass http://mob-ssl-pinning:8080/; }
    }
}
""")

# D3
write_file("ARCHITECTURE.md", """
# HPVuln Architecture

HPVuln is an isolated cybersecurity training target platform.

## Separation from HP Labs
HPVuln is completely separate from HP Labs. There is no shared code, no shared authentication, and no shared user data. HP Labs orchestrates user accounts and training progress, while HPVuln simply serves vulnerable applications and returns flags upon successful exploitation.

## Target Provisioning Flow
```
User -> [HP Labs] -> API Call -> [HPVuln Orchestrator (TBD)]
                                    |
                                    +-> Spawns Target Container (isolated net)
                                    +-> Injects LAB_FLAG via env var
                                    +-> Configures NGINX routing
```

## Flag Generation & Validation
Flags are generated using an HMAC-SHA256 of the Lab ID, User ID, and a secret salt. 
They take the format: `FLAG{hmac_hash}`.
HP Labs calculates the expected flag and validates it when submitted. HPVuln targets only receive the flag via environment variable at startup and store it (e.g., `/etc/flag` or memory) waiting to be retrieved.

## Target Isolation Model
Each target runs in its own Docker container with its own isolated bridge network (`internal: true`). 
The registry and management services run on a separate network. Traffic enters via the NGINX reverse proxy, which is connected to all target networks and the external network.

## Domains
- **Web**: Classic web vulnerabilities (SQLi, XSS, SSRF, etc.)
- **API**: REST & GraphQL specific vulnerabilities (BOLA, BFLA, Mass Assignment)
- **Mobile**: Mobile backend simulation (Insecure Storage, Weak Crypto, SSL Pinning bypass)
- **Network**: Infrastructure services (FTP, SSH, Telnet, SNMP, SMTP)

## Security Considerations
- **Genuine Vulnerabilities**: All targets contain actual exploitable flaws, not simulated regex-based pseudo-vulns.
- **No Scanner Evasion**: Targets do not employ User-Agent checks or WAF-like rules to artificially block automated scanners.
- **Flag Storage**: Flags are never hardcoded. They are injected at runtime.
""")
