import re

with open("docker-compose.yml", "r") as f:
    content = f.read()

service_block = """
  web-price-manipulation:
    build: ./domains/web/price-manipulation
    ports:
      - "8250:8080"
    networks:
      - net_web_050
    environment:
      - LAB_FLAG=${LAB_FLAG:-FLAG{DEFAULT_NOT_SET}}
    restart: unless-stopped
"""

network_block = """
  net_web_050:
    driver: bridge
"""

# Append to services
content = content.replace("networks:\n", service_block + "\nnetworks:\n")
# Append to networks
content = content + network_block

with open("docker-compose.yml", "w") as f:
    f.write(content)

print("Updated docker-compose.yml")
