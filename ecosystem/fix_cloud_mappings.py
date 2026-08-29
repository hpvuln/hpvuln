import os
import re
import json

md_path = r"C:\Users\VIJAY\.gemini\antigravity\brain\29873dc5-4eb6-4409-b7ab-10a1366b83cf\hpvuln_architecture.md"

with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

vulns = []
registry_mappings = []

for line in lines:
    if "cloud.hpvuln.in" in line and "|" in line:
        parts = [p.strip() for p in line.split("|")]
        # Line format: | Vulnerability Concept | HPLabs Labs | Target Family | Application | Subdomain | Natural Functionality | Environment Type | Status |
        if len(parts) > 7:
            vuln_concept = parts[1]
            func = parts[6]
            safe_v = re.sub(r'[^a-zA-Z0-9]', '_', vuln_concept.lower())
            
            # Generate a mock lab_id for the registry integration
            lab_id = f"cloud-{safe_v[:10]}-001"
            vuln_id = "VULN-" + safe_v.upper()[:15]
            
            vulns.append((vuln_concept, func))
            registry_mappings.append((lab_id, vuln_id, "hpvuln-cloud"))

print(f"Found {len(vulns)} primary/variant vulnerabilities for Cloud.")

# Save mappings
with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\cloud_registry_mappings.json", "w") as f:
    json.dump(registry_mappings, f, indent=2)

print("Saved cloud_registry_mappings.json")
