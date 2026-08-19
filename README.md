# HPVuln — Isolated Cybersecurity Training Target Platform

**HPVuln** is the vulnerable target infrastructure for HP Labs (hplabs.in).
It provisions, manages, and health-checks isolated Docker-based lab environments.

## Separation

| Project | Repository | Domain | Purpose |
|---------|------------|--------|---------|
| HP Labs | HP-Labs/Labs | hplabs.in | Learning platform UI, auth, XP, progress |
| HPVuln | HP-Labs/HPVuln | hpvuln.in | Vulnerable target infra, flag validation |

No HP Labs code, authentication, user data, or secrets exist in this repository.

## Architecture

```
HP Labs UI → POST /api/labs/start → HPVuln provisions isolated Docker container
           → Student exploits target manually
           → Student submits flag to HP Labs
           → HP Labs → POST /api/labs/:id/flag → HPVuln validates (HMAC)
           → HP Labs marks lab complete
```

## Quick Start (Development)

```bash
cd registry
npm install
cp ../.env.example ../.env
# Edit .env with your secrets
npm run dev
```

## Docker (Full Stack)

```bash
cp .env.example .env
# Edit .env
docker compose up --build
```

## Lab Hostnames

Targets are designed for future deployment at:
- `001.lab.hpvuln.in`
- `002.lab.hpvuln.in`
- etc.

In development, targets are accessible via `localhost:<port>`.

## Domain Coverage

| Domain | Status |
|--------|--------|
| Web Pentesting | ✅ Active |
| API Pentesting | ✅ Active |
| Mobile Pentesting | ✅ Active |
| Network Pentesting | ✅ Active |
| Active Directory | 🔜 Coming Soon |
| Cloud | 🔜 Coming Soon |
| Wireless | 🔜 Coming Soon |
| IoT | 🔜 Coming Soon |
| OT/ICS | 🔜 Coming Soon |
| Kubernetes | 🔜 Coming Soon |
| Containers | 🔜 Coming Soon |
| Hardware/Firmware | 🔜 Coming Soon |

## Security Notes

- Vulnerable targets are isolated in Docker containers on private bridge networks
- No cross-lab network access
- Flags validated server-side via HMAC — random strings rejected
- No scanner evasion logic in any target
- Lab completion requires manual investigation, not automated scanner results
- Secrets via environment variables only — never committed
