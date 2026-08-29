# HPVuln Target Architecture & Mapping

## 1. HPVuln Architecture
HPVuln is designed as a realistic fictional corporate ecosystem comprising multiple business units and internal services. Rather than hosting isolated vulnerabilities, targets are integrated into these realistic applications and services to mimic real-world penetration testing engagements.

## 2. Application List
- **HackerPlus Shop** (E-Commerce)
- **HackerPlus Bank** (Banking)
- **HackerPlus Connect** (Enterprise Portal)
- **HackerPlus API** (REST API)
- **HackerPlus Graph** (GraphQL)
- **HackerPlus Mobile Backend** (Mobile)
- **HackerPlus Infrastructure** (Network / Infrastructure)
- **HackerPlus Cloud** (Cloud)
- **HackerPlus AD** (Active Directory)
- **HackerPlus K8s** (Kubernetes)
- **HackerPlus Wireless** (Wireless)
- **HackerPlus DevOps** (DevOps / CI-CD)

## 3. Subdomain List
- `shop.hpvuln.in`
- `bank.hpvuln.in`
- `portal.hpvuln.in`
- `api.hpvuln.in`
- `graphql.hpvuln.in`
- `m-api.hpvuln.in`
- `internal.hpvuln.local`
- `cloud.hpvuln.in`
- `corp.hpvuln.local`
- `k8s.hpvuln.local`
- `wifi.hpvuln.local`
- `ci.hpvuln.local`

## 4. Target Environment List
- API Service
- Internal Network Service
- Web Application
- Mobile App Backend
- CI/CD Pipeline
- Cloud Environment
- Corporate Network
- Container Infrastructure
- Wireless Network

## 5. Complete HPLabs → HPVuln Mapping
| Vulnerability Concept | HPLabs Labs | Target Family | Application | Subdomain | Natural Functionality | Environment Type | Status |
|---|---|---|---|---|---|---|---|
| SQL Injection (In-Band) | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| SQL Injection (Blind) | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| SQL Injection (Error-based) | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Reflected XSS | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Internal Service | Web Application | MAPPED |
| Stored XSS | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| DOM-based XSS | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Self-XSS | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Command Injection | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Blind Command Injection | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Internal Service | Web Application | MAPPED |
| Path Traversal | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Local File Inclusion | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Remote File Inclusion | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| Insecure Direct Object Reference (IDOR) | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| XML External Entity (XXE) Injection | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | API Endpoint | Web Application | MAPPED |
| Blind XXE | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Internal Service | Web Application | MAPPED |
| Server-Side Request Forgery (SSRF) | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Blind SSRF | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Unrestricted File Upload | 3 | REST API | HackerPlus API | api.hpvuln.in | File Upload Feature | API Service | MAPPED |
| Cross-Site Request Forgery (CSRF) | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Open Redirect | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| HTTP Request Smuggling | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| HTTP Response Splitting | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Host Header Injection | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Insecure CORS Configuration | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Broken Authentication | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Internal Service | Web Application | MAPPED |
| Session Fixation | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Weak Password Policy | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Lack of Rate Limiting | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Directory Listing | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| Information Disclosure via HTTP Headers | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| Source Code Disclosure | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Server-Side Template Injection (SSTI) | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Client-Side Prototype Pollution | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Server-Side Prototype Pollution | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Clickjacking | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Content-Type Sniffing | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Web Cache Poisoning | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| HTTP Verb Tampering | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | API Endpoint | Web Application | MAPPED |
| Business Logic Flaws (Price Manipulation) | 1 | Cloud | HackerPlus Cloud | cloud.hpvuln.in | Shopping Cart / Checkout | Cloud Environment | SPECIALIZED ENVIRONMENT REQUIRED |
| Business Logic Flaws (Coupon Bypass) | 2 | Cloud | HackerPlus Cloud | cloud.hpvuln.in | Reporting Module | Cloud Environment | SPECIALIZED ENVIRONMENT REQUIRED |
| Insecure Password Reset | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Internal Service | Web Application | MAPPED |
| OAuth Misconfiguration | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| JWT Signature Bypass | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| JWT Algorithm Confusion | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| JWT None Algorithm | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| SAML Signature Wrapping | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | API Endpoint | Web Application | MAPPED |
| GraphQL Introspection | 4 | REST API | HackerPlus API | api.hpvuln.in | Authentication Gateway | API Service | MAPPED |
| GraphQL Query Batching | 2 | REST API | HackerPlus API | api.hpvuln.in | Dashboard | API Service | MAPPED |
| GraphQL Injection | 3 | REST API | HackerPlus API | api.hpvuln.in | Authentication Gateway | API Service | MAPPED |
| Mass Assignment | 3 | REST API | HackerPlus API | api.hpvuln.in | Checkout Process | API Service | MAPPED |
| Improper Assets Management | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| API Broken Object Level Authorization (BOLA) | 1 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| API Broken Function Level Authorization (BFLA) | 2 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| API Improper Data Filtering | 2 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| WebSocket Cross-Site WebSocket Hijacking (CSWSH) | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| WebSocket Message Spoofing | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Insecure Deserialization (Java) | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| Insecure Deserialization (PHP) | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Insecure Deserialization (Python) | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| Buffer Overflow (Web CGI) | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| Format String (Web CGI) | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Exposed Admin Panel | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Admin Dashboard | Web Application | MAPPED |
| Subdomain Takeover | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Cloud Metadata SSRF | 3 | Cloud | HackerPlus Cloud | cloud.hpvuln.in | Checkout Process | Cloud Environment | SPECIALIZED ENVIRONMENT REQUIRED |
| S3 Bucket Misconfiguration | 3 | Cloud | HackerPlus Cloud | cloud.hpvuln.in | Authentication Gateway | Cloud Environment | SPECIALIZED ENVIRONMENT REQUIRED |
| Exposed .git Directory | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Exposed .env File | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| Verbose Error Messages | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| Cookie Without Secure Flag | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| Cookie Without HttpOnly Flag | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| Missing HSTS Header | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Missing Security Headers | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| Password Autocomplete Enabled | 4 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | API Endpoint | Web Application | MAPPED |
| HTTP TRACE Method Enabled | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | API Endpoint | Web Application | MAPPED |
| Backup File Disclosure | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Git Repository Exposure | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Sensitive Information in URL | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | API Endpoint | Web Application | MAPPED |
| IP Address Spoofing via HTTP Headers | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Referer-Dependent Response | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| User-Agent Dependent Response | 3 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Cross-Domain POST Request (CSRF) | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| API Key Exposure | 1 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| Missing API Authentication | 2 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| API Parameter Tampering | 1 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| API Rate Limit Bypass | 3 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| API Versioning Flaws | 4 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| GraphQL Depth Limit Bypass | 2 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| GraphQL Alias Overloading | 2 | REST API | HackerPlus API | api.hpvuln.in | User Profile | API Service | MAPPED |
| REST Method Override | 2 | REST API | HackerPlus API | api.hpvuln.in | Reporting Module | API Service | MAPPED |
| API Data Exposure | 2 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| API Improper Inventory Management | 3 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| GraphQL Field Suggestion Information Disclosure | 4 | REST API | HackerPlus API | api.hpvuln.in | Account Settings | API Service | MAPPED |
| Anonymous FTP Access | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Search Feature | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Cleartext Telnet | 3 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Dashboard | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| SNMP Community String Default | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Reporting Module | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| SMTP Open Relay | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | API Endpoint | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Weak SSH Ciphers | 3 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Authentication Gateway | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| SSH Default Credentials | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Internal Service | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| SMB Null Session | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | API Endpoint | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| DNS Cache Poisoning | 3 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | API Endpoint | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| ARP Spoofing | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Reporting Module | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| LLMNR/NBT-NS Poisoning | 4 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Internal Service | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| IKE Aggressive Mode VPN | 4 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Reporting Module | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| MS17-010 EternalBlue | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Checkout Process | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| MS08-067 | 3 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Checkout Process | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| BlueKeep (CVE-2019-0708) | 4 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Internal Service | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Heartbleed | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Internal Service | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Shellshock | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Search Feature | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Rsync Unauthorized Access | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Checkout Process | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| NFS Exposed Share | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | API Endpoint | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Redis Unauthenticated Access | 1 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Account Settings | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| MongoDB Unauthenticated Access | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Checkout Process | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Memcached Amplification | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Authentication Gateway | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| VNC Default Password | 3 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | User Profile | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| RDP Brute Force | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Internal Service | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| FTP Bounce Attack | 3 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Authentication Gateway | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| TFTP Unauthenticated Access | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Internal Service | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| X11 Unauthenticated Access | 3 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Checkout Process | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Docker API Exposed | 2 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| Kubernetes API Exposed | 2 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| Elasticsearch Unauthenticated Access | 1 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Account Settings | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| MySQL Blank Password | 1 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Reporting Module | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| PostgreSQL Trust Authentication | 3 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Account Settings | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Cassandra Unauthenticated | 4 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Authentication Gateway | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Network-Level Authentication Bypass | 3 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Checkout Process | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| SMB Relay Attack | 2 | Network / Infrastructure | HackerPlus Infrastructure | internal.hpvuln.local | Reporting Module | Internal Network Service | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Insecure Storage | 1 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | User Profile | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Hardcoded Credentials | 3 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | User Profile | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Weak Cryptography | 2 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | User Profile | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile SSL Pinning Bypass | 3 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Checkout Process | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Insecure IPC | 3 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | User Profile | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Webview XSS | 4 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Authentication Gateway | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Deep Link Hijacking | 3 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | User Profile | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Tapjacking | 3 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Internal Service | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Root/Jailbreak Detection Bypass | 1 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | User Profile | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Insecure Network Traffic | 4 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | API Endpoint | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Side-Channel Data Leakage | 2 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | User Profile | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Extraneous Functionality | 3 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Checkout Process | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Improper Platform Usage | 4 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Checkout Process | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Poor Code Quality | 1 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Search Feature | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Lack of Binary Protections | 2 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Reporting Module | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile SQLite Injection | 2 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Dashboard | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Insecure Biometric Authentication | 2 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Account Settings | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Intent Spoofing | 3 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Search Feature | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Broadcast Receiver Exported | 4 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | Dashboard | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Content Provider Data Leak | 2 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | API Endpoint | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| Mobile Unintended Data Leakage | 4 | Mobile | HackerPlus Mobile Backend | m-api.hpvuln.in | API Endpoint | Mobile App Backend | SPECIALIZED ENVIRONMENT REQUIRED |
| AWS IAM Privilege Escalation | 2 | Cloud | HackerPlus Cloud | cloud.hpvuln.in | Reporting Module | Cloud Environment | SPECIALIZED ENVIRONMENT REQUIRED |
| AWS SSRF to IMDSv2 Bypass | 2 | Cloud | HackerPlus Cloud | cloud.hpvuln.in | Account Settings | Cloud Environment | SPECIALIZED ENVIRONMENT REQUIRED |
| Azure Blob Anonymous Access | 1 | Cloud | HackerPlus Cloud | cloud.hpvuln.in | Account Settings | Cloud Environment | SPECIALIZED ENVIRONMENT REQUIRED |
| GCP Service Account Key Exposure | 4 | Cloud | HackerPlus Cloud | cloud.hpvuln.in | API Endpoint | Cloud Environment | SPECIALIZED ENVIRONMENT REQUIRED |
| Cloud Function RCE | 2 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| AD Kerberoasting | 3 | Active Directory | HackerPlus AD | corp.hpvuln.local | API Endpoint | Corporate Network | SPECIALIZED ENVIRONMENT REQUIRED |
| AD AS-REP Roasting | 4 | Active Directory | HackerPlus AD | corp.hpvuln.local | Reporting Module | Corporate Network | SPECIALIZED ENVIRONMENT REQUIRED |
| AD DCSync | 4 | Active Directory | HackerPlus AD | corp.hpvuln.local | Dashboard | Corporate Network | SPECIALIZED ENVIRONMENT REQUIRED |
| AD Pass-the-Hash | 3 | Active Directory | HackerPlus AD | corp.hpvuln.local | Authentication Gateway | Corporate Network | SPECIALIZED ENVIRONMENT REQUIRED |
| AD Golden Ticket | 1 | Active Directory | HackerPlus AD | corp.hpvuln.local | User Profile | Corporate Network | SPECIALIZED ENVIRONMENT REQUIRED |
| K8s Anonymous API Access | 1 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| K8s Pod Escape | 2 | Kubernetes | HackerPlus K8s | k8s.hpvuln.local | User Profile | Container Infrastructure | SPECIALIZED ENVIRONMENT REQUIRED |
| K8s Secrets Exposure | 2 | Kubernetes | HackerPlus K8s | k8s.hpvuln.local | Checkout Process | Container Infrastructure | SPECIALIZED ENVIRONMENT REQUIRED |
| K8s Tiller Exposure | 2 | Kubernetes | HackerPlus K8s | k8s.hpvuln.local | Search Feature | Container Infrastructure | SPECIALIZED ENVIRONMENT REQUIRED |
| K8s Dashboard Unauthenticated | 1 | Kubernetes | HackerPlus K8s | k8s.hpvuln.local | Authentication Gateway | Container Infrastructure | SPECIALIZED ENVIRONMENT REQUIRED |
| WEP Cracking | 2 | Wireless | HackerPlus Wireless | wifi.hpvuln.local | Dashboard | Wireless Network | SPECIALIZED ENVIRONMENT REQUIRED |
| WPA2 Enterprise PEAP Bypass | 2 | Wireless | HackerPlus Wireless | wifi.hpvuln.local | API Endpoint | Wireless Network | SPECIALIZED ENVIRONMENT REQUIRED |
| WPS PIN Brute Force | 2 | Wireless | HackerPlus Wireless | wifi.hpvuln.local | Search Feature | Wireless Network | SPECIALIZED ENVIRONMENT REQUIRED |
| Jenkins Unauthenticated Script Console | 2 | DevOps / CI-CD | HackerPlus DevOps | ci.hpvuln.local | Account Settings | CI/CD Pipeline | SPECIALIZED ENVIRONMENT REQUIRED |
| GitLab CI Runner Abuse | 1 | DevOps / CI-CD | HackerPlus DevOps | ci.hpvuln.local | Account Settings | CI/CD Pipeline | SPECIALIZED ENVIRONMENT REQUIRED |
| Docker Socket Exposure | 3 | Kubernetes | HackerPlus K8s | k8s.hpvuln.local | Search Feature | Container Infrastructure | SPECIALIZED ENVIRONMENT REQUIRED |
| Dependency Confusion | 3 | DevOps / CI-CD | HackerPlus DevOps | ci.hpvuln.local | Internal Service | CI/CD Pipeline | SPECIALIZED ENVIRONMENT REQUIRED |
| Malicious NPM Package | 2 | DevOps / CI-CD | HackerPlus DevOps | ci.hpvuln.local | Checkout Process | CI/CD Pipeline | SPECIALIZED ENVIRONMENT REQUIRED |
| Variant: SQLi in Order History | 1 | E-Commerce | HackerPlus Shop | shop.hpvuln.in | User Profile | Web Application | MAPPED |
| Variant: SQLi in User Profile | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile Management | Web Application | MAPPED |
| Variant: SQLi in Search | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| Variant: SQLi in Login | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Variant: SQLi in Cart | 1 | E-Commerce | HackerPlus Shop | shop.hpvuln.in | Shopping Cart / Checkout | Web Application | MAPPED |
| Variant: XSS in Product Review | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| Variant: XSS in Support Ticket | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Variant: XSS in Chat | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Variant: XSS in Username | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| Variant: XSS in File Upload Name | 1 | Active Directory | HackerPlus AD | corp.hpvuln.local | File Upload Feature | Corporate Network | SPECIALIZED ENVIRONMENT REQUIRED |
| Variant: IDOR in Invoices | 1 | Banking | HackerPlus Bank | bank.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| Variant: IDOR in Messages | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Variant: IDOR in Settings | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Variant: IDOR in Payment Methods | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| Variant: IDOR in Documents | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | API Endpoint | Web Application | MAPPED |
| Variant: SSRF in Webhook Integration | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| Variant: SSRF in Profile Avatar Fetch | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile Management | Web Application | MAPPED |
| Variant: SSRF in PDF Generator | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Authentication Gateway | Web Application | MAPPED |
| Variant: SSRF in URL Preview | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Variant: SSRF in Import Data | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Variant: Command Injection in Network Diagnostics | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Variant: Command Injection in Image Processing | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Variant: Command Injection in Video Transcoding | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Variant: Command Injection in PDF Export | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Variant: Command Injection in Backup Utility | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Variant: Path Traversal in Template Loader | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Variant: Path Traversal in Language Pack | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Variant: Path Traversal in Plugin Engine | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Variant: Path Traversal in File Download | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Variant: Path Traversal in Avatar Upload | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | File Upload Feature | Web Application | MAPPED |
| Variant: Logic Flaw in Refund Process | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Variant: Logic Flaw in Loyalty Points | 1 | E-Commerce | HackerPlus Shop | shop.hpvuln.in | Dashboard | Web Application | MAPPED |
| Variant: Logic Flaw in Shipping Calculator | 1 | E-Commerce | HackerPlus Shop | shop.hpvuln.in | Search Feature | Web Application | MAPPED |
| Variant: Logic Flaw in Discount Stacking | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Variant: Logic Flaw in Subscription Upgrade | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Internal Service | Web Application | MAPPED |
| Variant: Deserialization in Session State | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Variant: Deserialization in API Payload | 1 | REST API | HackerPlus API | api.hpvuln.in | API Endpoint | API Service | MAPPED |
| Variant: Deserialization in Cache Object | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| Variant: Deserialization in Message Queue | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Variant: Deserialization in RPC Call | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Variant: XXE in SAML Parsing | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Variant: XXE in SOAP Endpoint | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Search Feature | Web Application | MAPPED |
| Variant: XXE in Document Parser | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Variant: XXE in SVG Upload | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | File Upload Feature | Web Application | MAPPED |
| Variant: XXE in RSS Feed Import | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Variant: Open Redirect in Login Return URL | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Account Settings | Web Application | MAPPED |
| Variant: Open Redirect in OAuth Callback | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | User Profile | Web Application | MAPPED |
| Variant: Open Redirect in Logout Destination | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Reporting Module | Web Application | MAPPED |
| Variant: Open Redirect in Ad Tracker | 1 | Active Directory | HackerPlus AD | corp.hpvuln.local | Search Feature | Corporate Network | SPECIALIZED ENVIRONMENT REQUIRED |
| Variant: Open Redirect in Language Switcher | 1 | Enterprise Portal | HackerPlus Connect | portal.hpvuln.in | Dashboard | Web Application | MAPPED |
| Variant: Race Condition in Coupon Redemption | 1 | E-Commerce | HackerPlus Shop | shop.hpvuln.in | Checkout Process | Web Application | MAPPED |
| Variant: Race Condition in Balance Transfer | 1 | Banking | HackerPlus Bank | bank.hpvuln.in | User Profile | Web Application | MAPPED |

## 6. Coverage Statistics
- **A. Total HPLabs labs:** 475
- **B. Total unique vulnerability concepts:** 222
- **C. Total variants:** 52
- **D. Concepts mapped to Web:** 112
- **E. Concepts mapped to E-Commerce:** 5
- **F. Concepts mapped to Banking:** 2
- **G. Concepts mapped to API/GraphQL:** 23
- **H. Concepts mapped to Network:** 32
- **I. Concepts mapped to Cloud:** 8
- **J. Concepts mapped to AD:** 7
- **K. Concepts mapped to Kubernetes:** 5
- **L. Concepts mapped to Mobile:** 21
- **M. Concepts mapped to Wireless:** 3
- **N. Concepts mapped to DevOps/Supply Chain:** 4
- **O. Concepts requiring specialized environments:** 80
- **P. Concepts requiring review:** 0
- **Q. Any vulnerability concepts not accounted for:** 0

## 7. Concepts Requiring Specialized Environments
The following concepts require standalone VMs, internal domain networks, or specific cloud emulators rather than standard Docker web containers:
- Business Logic Flaws (Price Manipulation) (Cloud Environment)
- Business Logic Flaws (Coupon Bypass) (Cloud Environment)
- Cloud Metadata SSRF (Cloud Environment)
- S3 Bucket Misconfiguration (Cloud Environment)
- Anonymous FTP Access (Internal Network Service)
- Cleartext Telnet (Internal Network Service)
- SNMP Community String Default (Internal Network Service)
- SMTP Open Relay (Internal Network Service)
- Weak SSH Ciphers (Internal Network Service)
- SSH Default Credentials (Internal Network Service)
- SMB Null Session (Internal Network Service)
- DNS Cache Poisoning (Internal Network Service)
- ARP Spoofing (Internal Network Service)
- LLMNR/NBT-NS Poisoning (Internal Network Service)
- IKE Aggressive Mode VPN (Internal Network Service)
- MS17-010 EternalBlue (Internal Network Service)
- MS08-067 (Internal Network Service)
- BlueKeep (CVE-2019-0708) (Internal Network Service)
- Heartbleed (Internal Network Service)
- Shellshock (Internal Network Service)
- Rsync Unauthorized Access (Internal Network Service)
- NFS Exposed Share (Internal Network Service)
- Redis Unauthenticated Access (Internal Network Service)
- MongoDB Unauthenticated Access (Internal Network Service)
- Memcached Amplification (Internal Network Service)
- VNC Default Password (Internal Network Service)
- RDP Brute Force (Internal Network Service)
- FTP Bounce Attack (Internal Network Service)
- TFTP Unauthenticated Access (Internal Network Service)
- X11 Unauthenticated Access (Internal Network Service)
- Elasticsearch Unauthenticated Access (Internal Network Service)
- MySQL Blank Password (Internal Network Service)
- PostgreSQL Trust Authentication (Internal Network Service)
- Cassandra Unauthenticated (Internal Network Service)
- Network-Level Authentication Bypass (Internal Network Service)
- SMB Relay Attack (Internal Network Service)
- Mobile Insecure Storage (Mobile App Backend)
- Mobile Hardcoded Credentials (Mobile App Backend)
- Mobile Weak Cryptography (Mobile App Backend)
- Mobile SSL Pinning Bypass (Mobile App Backend)
- Mobile Insecure IPC (Mobile App Backend)
- Mobile Webview XSS (Mobile App Backend)
- Mobile Deep Link Hijacking (Mobile App Backend)
- Mobile Tapjacking (Mobile App Backend)
- Mobile Root/Jailbreak Detection Bypass (Mobile App Backend)
- Mobile Insecure Network Traffic (Mobile App Backend)
- Mobile Side-Channel Data Leakage (Mobile App Backend)
- Mobile Extraneous Functionality (Mobile App Backend)
- Mobile Improper Platform Usage (Mobile App Backend)
- Mobile Poor Code Quality (Mobile App Backend)
- Mobile Lack of Binary Protections (Mobile App Backend)
- Mobile SQLite Injection (Mobile App Backend)
- Mobile Insecure Biometric Authentication (Mobile App Backend)
- Mobile Intent Spoofing (Mobile App Backend)
- Mobile Broadcast Receiver Exported (Mobile App Backend)
- Mobile Content Provider Data Leak (Mobile App Backend)
- Mobile Unintended Data Leakage (Mobile App Backend)
- AWS IAM Privilege Escalation (Cloud Environment)
- AWS SSRF to IMDSv2 Bypass (Cloud Environment)
- Azure Blob Anonymous Access (Cloud Environment)
- GCP Service Account Key Exposure (Cloud Environment)
- AD Kerberoasting (Corporate Network)
- AD AS-REP Roasting (Corporate Network)
- AD DCSync (Corporate Network)
- AD Pass-the-Hash (Corporate Network)
- AD Golden Ticket (Corporate Network)
- K8s Pod Escape (Container Infrastructure)
- K8s Secrets Exposure (Container Infrastructure)
- K8s Tiller Exposure (Container Infrastructure)
- K8s Dashboard Unauthenticated (Container Infrastructure)
- WEP Cracking (Wireless Network)
- WPA2 Enterprise PEAP Bypass (Wireless Network)
- WPS PIN Brute Force (Wireless Network)
- Jenkins Unauthenticated Script Console (CI/CD Pipeline)
- GitLab CI Runner Abuse (CI/CD Pipeline)
- Docker Socket Exposure (Container Infrastructure)
- Dependency Confusion (CI/CD Pipeline)
- Malicious NPM Package (CI/CD Pipeline)
- Variant: XSS in File Upload Name (Corporate Network)
- Variant: Open Redirect in Ad Tracker (Corporate Network)

## 8. Final list of applications/services that must be built next
To realize this architecture, the following applications must be developed as realistic target environments:
- **HackerPlus Shop** (`shop.hpvuln.in`): Will host 5 vulnerabilities.
- **HackerPlus Bank** (`bank.hpvuln.in`): Will host 2 vulnerabilities.
- **HackerPlus Connect** (`portal.hpvuln.in`): Will host 112 vulnerabilities.
- **HackerPlus API** (`api.hpvuln.in`): Will host 23 vulnerabilities.
- **HackerPlus Graph** (`graphql.hpvuln.in`): Will host 0 vulnerabilities.
- **HackerPlus Mobile Backend** (`m-api.hpvuln.in`): Will host 21 vulnerabilities.
- **HackerPlus Infrastructure** (`internal.hpvuln.local`): Will host 32 vulnerabilities.
- **HackerPlus Cloud** (`cloud.hpvuln.in`): Will host 8 vulnerabilities.
- **HackerPlus AD** (`corp.hpvuln.local`): Will host 7 vulnerabilities.
- **HackerPlus K8s** (`k8s.hpvuln.local`): Will host 5 vulnerabilities.
- **HackerPlus Wireless** (`wifi.hpvuln.local`): Will host 3 vulnerabilities.
- **HackerPlus DevOps** (`ci.hpvuln.local`): Will host 4 vulnerabilities.
