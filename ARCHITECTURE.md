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
