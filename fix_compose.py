import re

with open("docker-compose.yml", "r") as f:
    content = f.read()

# It's currently corrupted around web-sqli-basic. Let's just fix it.
# Actually, the easiest way to fix docker-compose.yml is to run build_hpvuln.py
# since it doesn't overwrite our new files, it just writes the ones it knows about.
