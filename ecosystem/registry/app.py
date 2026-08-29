import os
import json
import time
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

INTEGRATION_SECRET = os.environ.get('HPVULN_INTEGRATION_SECRET', 'dev-secret-key')

# In-memory stores
TARGETS = {}
MAPPINGS = {}

def authenticate():
    auth_header = request.headers.get('Authorization')
    if not auth_header or auth_header != f"Bearer {INTEGRATION_SECRET}":
        return False
    return True

@app.before_request
def require_auth():
    # Only protect integration routes, but actually we protect everything since this is an internal API
    if not authenticate():
        return jsonify({"error": "Unauthorized"}), 401

@app.route('/integration/v1/targets', methods=['GET'])
def list_targets():
    return jsonify({"targets": list(TARGETS.values())})

@app.route('/integration/v1/targets/<target_id>', methods=['GET'])
def get_target(target_id):
    if target_id not in TARGETS:
        return jsonify({"error": "Target not found"}), 404
    return jsonify(TARGETS[target_id])

@app.route('/integration/v1/mapping/<lab_id>', methods=['GET'])
def resolve_mapping(lab_id):
    if lab_id not in MAPPINGS:
        return jsonify({"error": "No mapping found for this lab ID"}), 404
    
    mapping = MAPPINGS[lab_id]
    target = TARGETS.get(mapping["targetId"])
    
    if not target:
        return jsonify({"error": "Mapped target does not exist"}), 500
        
    return jsonify({
        "labId": lab_id,
        "vulnerabilityId": mapping["vulnerabilityId"],
        "targetId": target["targetId"],
        "targetVersion": mapping["targetVersion"],
        "environment": mapping["environment"],
        "mappingStatus": mapping["mappingStatus"],
        "targetUrl": target["baseUrl"],
        "healthStatus": target["healthStatus"]
    })

@app.route('/integration/v1/health-check', methods=['POST'])
def trigger_health_check():
    # Asynchronously check health of all targets (synchronous for simplicity in this MVP)
    for t_id, target in TARGETS.items():
        try:
            res = requests.get(target["internalUrl"], timeout=2)
            if res.status_code == 200:
                target["healthStatus"] = "healthy"
            else:
                target["healthStatus"] = "degraded"
        except:
            target["healthStatus"] = "unavailable"
            
        target["lastVerificationTime"] = time.time()
        
    return jsonify({"status": "Health checks completed", "targets": list(TARGETS.values())})

def initialize_registry():
    # Hardcoded registry structure based on the architecture, which would eventually be read from a database or config
    global TARGETS, MAPPINGS
    
    base_targets = [
        {"id": "hpvuln-shop", "name": "Shop", "family": "E-Commerce", "type": "web", "subdomain": "shop.hpvuln.in", "port": 8081, "internal": "http://shop:8080"},
        {"id": "hpvuln-bank", "name": "Bank", "family": "Banking", "type": "web", "subdomain": "bank.hpvuln.in", "port": 8082, "internal": "http://bank:8080"},
        {"id": "hpvuln-portal", "name": "Connect", "family": "Enterprise", "type": "web", "subdomain": "portal.hpvuln.in", "port": 8083, "internal": "http://portal:8080"},
        {"id": "hpvuln-api", "name": "API Gateway", "family": "REST API", "type": "api", "subdomain": "api.hpvuln.in", "port": 8084, "internal": "http://api:8080"},
        {"id": "hpvuln-graph", "name": "Graph", "family": "GraphQL", "type": "api", "subdomain": "graphql.hpvuln.in", "port": 8085, "internal": "http://graph:8080"},
        {"id": "hpvuln-mobile", "name": "Mobile Backend", "family": "Mobile", "type": "api", "subdomain": "m-api.hpvuln.in", "port": 8086, "internal": "http://mobile_api:8080"},
        {"id": "hpvuln-infra", "name": "Infrastructure", "family": "Network / Infrastructure", "type": "web", "subdomain": "internal.hpvuln.local", "port": 8087, "internal": "http://infra:8080"},
        {"id": "hpvuln-cloud", "name": "Cloud", "family": "Cloud", "type": "api", "subdomain": "cloud.hpvuln.in", "port": 8088, "internal": "http://cloud:8080"},
        {"id": "hpvuln-ad", "name": "AD", "family": "Active Directory", "type": "web", "subdomain": "corp.hpvuln.local", "port": 8089, "internal": "http://ad:8080"},
        {"id": "hpvuln-k8s", "name": "K8s", "family": "Kubernetes", "type": "api", "subdomain": "k8s.hpvuln.local", "port": 8090, "internal": "http://k8s:8080"},
        {"id": "hpvuln-wifi", "name": "Wireless", "family": "Wireless", "type": "web", "subdomain": "wifi.hpvuln.local", "port": 8091, "internal": "http://wifi:8080"},
        {"id": "hpvuln-ci", "name": "DevOps", "family": "DevOps / CI-CD", "type": "web", "subdomain": "ci.hpvuln.local", "port": 8092, "internal": "http://ci:8080"}
    ]
    
    for t in base_targets:
        TARGETS[t["id"]] = {
            "targetId": t["id"],
            "targetName": t["name"],
            "targetFamily": t["family"],
            "applicationType": t["type"],
            "subdomain": t["subdomain"],
            # Base URL uses internal docker network names for server-side resolution, 
            # or could use localhost depending on context. For HPLabs integration, 
            # we provide the local development URL for now.
            "baseUrl": f"http://localhost:{t['port']}", 
            "internalUrl": t["internal"],
            "environmentType": "production-simulation",
            "status": "online",
            "version": "1.0.0",
            "supportedVulnerabilityConcepts": [],
            "mappedLabIds": [],
            "healthStatus": "unknown",
            "deploymentStatus": "deployed",
            "lastVerificationTime": time.time()
        }

    # Simulate parsing the architecture md to populate mappings
    # In a real scenario, this would read hpvuln_architecture.md directly
    # For now, we mock a few mappings to prove the integration contract works
    mock_mappings = [
        ("web-med-005", "VULN-SQLI", "hpvuln-shop"),
        ("api-high-001", "VULN-BOLA", "hpvuln-api"),
        ("mobile-crit-002", "VULN-BFLA", "hpvuln-mobile"),
        ("infra-crit-001", "VULN-RCE", "hpvuln-infra"),
        ("cloud-business_l-001", "VULN-BUSINESS_LOGIC_", "hpvuln-cloud"),
        ("cloud-cloud_meta-001", "VULN-CLOUD_METADATA_", "hpvuln-cloud"),
        ("cloud-s3_bucket_-001", "VULN-S3_BUCKET_MISCO", "hpvuln-cloud"),
        ("cloud-aws_iam_pr-001", "VULN-AWS_IAM_PRIVILE", "hpvuln-cloud"),
        ("cloud-aws_ssrf_t-001", "VULN-AWS_SSRF_TO_IMD", "hpvuln-cloud"),
        ("cloud-azure_blob-001", "VULN-AZURE_BLOB_ANON", "hpvuln-cloud"),
        ("cloud-gcp_servic-001", "VULN-GCP_SERVICE_ACC", "hpvuln-cloud"),
        ("ad-ad_kerbero-001", "VULN-AD_KERBEROASTIN", "hpvuln-ad"),
        ("ad-ad_as_rep_-001", "VULN-AD_AS_REP_ROAST", "hpvuln-ad"),
        ("ad-ad_dcsync-001", "VULN-AD_DCSYNC", "hpvuln-ad"),
        ("ad-ad_pass_th-001", "VULN-AD_PASS_THE_HAS", "hpvuln-ad"),
        ("ad-ad_golden_-001", "VULN-AD_GOLDEN_TICKE", "hpvuln-ad"),
        ("ad-variant__x-001", "VULN-VARIANT__XSS_IN", "hpvuln-ad"),
        ("ad-variant__o-001", "VULN-VARIANT__OPEN_R", "hpvuln-ad"),
        ("k8s-k8s_pod_es-001", "VULN-K8S_POD_ESCAPE", "hpvuln-k8s"),
        ("k8s-k8s_secret-001", "VULN-K8S_SECRETS_EXP", "hpvuln-k8s"),
        ("k8s-k8s_tiller-001", "VULN-K8S_TILLER_EXPO", "hpvuln-k8s"),
        ("k8s-k8s_dashbo-001", "VULN-K8S_DASHBOARD_U", "hpvuln-k8s"),
        ("k8s-docker_soc-001", "VULN-DOCKER_SOCKET_E", "hpvuln-k8s"),
        ("wifi-wep_cracki-001", "VULN-WEP_CRACKING", "hpvuln-wifi"),
        ("wifi-wpa2_enter-001", "VULN-WPA2_ENTERPRISE", "hpvuln-wifi"),
        ("wifi-wps_pin_br-001", "VULN-WPS_PIN_BRUTE_F", "hpvuln-wifi"),
        ("ci-jenkins_un-001", "VULN-JENKINS_UNAUTHE", "hpvuln-ci"),
        ("ci-gitlab_ci_-001", "VULN-GITLAB_CI_RUNNE", "hpvuln-ci"),
        ("ci-dependency-001", "VULN-DEPENDENCY_CONF", "hpvuln-ci"),
        ("ci-malicious_-001", "VULN-MALICIOUS_NPM_P", "hpvuln-ci")
    ]
    
    for lab_id, vuln_id, target_id in mock_mappings:
        MAPPINGS[lab_id] = {
            "labId": lab_id,
            "vulnerabilityId": vuln_id,
            "targetId": target_id,
            "targetVersion": "1.0.0",
            "environment": "production-simulation",
            "mappingStatus": "verified"
        }
        TARGETS[target_id]["mappedLabIds"].append(lab_id)
        if vuln_id not in TARGETS[target_id]["supportedVulnerabilityConcepts"]:
            TARGETS[target_id]["supportedVulnerabilityConcepts"].append(vuln_id)

initialize_registry()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
