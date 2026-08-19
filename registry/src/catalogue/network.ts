// ============================================================
// HPVuln — Network Pentesting Target Catalogue
// 30 vulnerability targets — READY + COMING_SOON
// ============================================================

import type { TargetRegistryEntry } from '../types';

const ISO     = { networkMode: 'bridge' as const, allowOutbound: false, memoryLimitMb: 64, cpuShares: 128 };
const HC_TCP  = { type: 'tcp' as const, timeoutMs: 5000 };
const HC_HTTP = { type: 'http' as const, path: '/health', expectedStatus: 200, timeoutMs: 5000 };
const FM      = 'hmac' as const;

function netEntry(
  labId: string, labNumber: string, name: string, shortDescription: string,
  severity: TargetRegistryEntry['severity'],
  targetStatus: TargetRegistryEntry['targetStatus'],
  targetImage: string,
  targetPort: number,
  targetHostname: string,
  targetProtocol: TargetRegistryEntry['targetProtocol'],
  useTcpHealth: boolean
): TargetRegistryEntry {
  return {
    labId,
    vulnerabilityId: labId,
    labNumber,
    name,
    shortDescription,
    domain: 'network',
    severity,
    targetType: 'network-service',
    targetStatus,
    targetImage,
    targetPort,
    targetProtocol,
    targetHostname,
    healthCheck: useTcpHealth ? HC_TCP : HC_HTTP,
    flagValidationMode: FM,
    isolationProfile: ISO,
  };
}

export const NETWORK_TARGETS: TargetRegistryEntry[] = [

  // ─── Information ──────────────────────────────────────────
  netEntry('net-info-001','400','Open Port Discovery',
    'Practice nmap port scanning to identify open services on a target network host.',
    'information','READY','hpvuln/net-open-ports:latest',11001,'400.lab.hpvuln.in','tcp',true),
  netEntry('net-info-002','401','Service Banner Grabbing',
    'Use netcat and nmap to grab service banners revealing software versions and OS information.',
    'information','READY','hpvuln/net-banner-grab:latest',11002,'401.lab.hpvuln.in','tcp',true),
  netEntry('net-info-003','402','SNMP Default Community String',
    'SNMP agent responds to queries using the default public community string, exposing system information.',
    'information','READY','hpvuln/net-snmp-default:latest',11003,'402.lab.hpvuln.in','udp',true),
  netEntry('net-info-004','403','DNS Zone Transfer',
    'DNS server permits zone transfer (AXFR) to any requestor, exposing the complete zone record set.',
    'information','READY','hpvuln/net-dns-zone-transfer:latest',11004,'403.lab.hpvuln.in','tcp',true),
  netEntry('net-info-005','404','SMTP Open Relay',
    'SMTP server permits relaying mail from any sender to any recipient without authentication.',
    'information','READY','hpvuln/net-smtp-relay:latest',11005,'404.lab.hpvuln.in','tcp',true),
  netEntry('net-info-006','405','FTP Anonymous Login',
    'FTP server permits anonymous access, exposing files without requiring credentials.',
    'information','READY','hpvuln/net-ftp-anon:latest',11006,'405.lab.hpvuln.in','tcp',true),
  netEntry('net-info-007','406','Telnet Service Running',
    'Telnet service transmits all data including credentials in plaintext, interceptable by MitM.',
    'information','READY','hpvuln/net-telnet:latest',11007,'406.lab.hpvuln.in','tcp',true),
  netEntry('net-info-008','407','TFTP Service Running',
    'TFTP service requires no authentication, allowing reading of any accessible file by path.',
    'information','COMING_SOON','',11008,'407.lab.hpvuln.in','udp',true),
  netEntry('net-info-009','408','NTP Amplification Vulnerability',
    'NTP server responds to monlist queries, usable as a DDoS amplification vector.',
    'information','COMING_SOON','',11009,'408.lab.hpvuln.in','udp',true),
  netEntry('net-info-010','409','Finger Service User Disclosure',
    'Finger protocol service reveals active user accounts and login information.',
    'information','COMING_SOON','',11010,'409.lab.hpvuln.in','tcp',true),

  // ─── Low ──────────────────────────────────────────────────
  netEntry('net-low-001','410','SSH Weak Cipher Configuration',
    'SSH server is configured with weak or deprecated ciphers and key exchange algorithms.',
    'low','READY','hpvuln/net-ssh-weak-config:latest',11101,'410.lab.hpvuln.in','tcp',true),
  netEntry('net-low-002','411','SSL/TLS Weak Protocol (SSLv3 or TLS 1.0)',
    'Service accepts SSLv3 or TLS 1.0 connections, vulnerable to POODLE and related downgrade attacks.',
    'low','READY','hpvuln/net-tls-weak:latest',11102,'411.lab.hpvuln.in','tcp',true),
  netEntry('net-low-003','412','SSL/TLS Weak Cipher Suite (RC4 or DES)',
    'TLS service supports RC4 or DES cipher suites considered cryptographically broken.',
    'low','COMING_SOON','',11103,'412.lab.hpvuln.in','tcp',true),
  netEntry('net-low-004','413','Self-Signed TLS Certificate',
    'Service presents a self-signed certificate that cannot be verified, weakening trust validation.',
    'low','COMING_SOON','',11104,'413.lab.hpvuln.in','tcp',true),
  netEntry('net-low-005','414','RDP Enabled Without Network Level Authentication',
    'Remote Desktop service is accessible without NLA pre-authentication, increasing attack surface.',
    'low','COMING_SOON','',11105,'414.lab.hpvuln.in','tcp',true),

  // ─── Medium ───────────────────────────────────────────────
  netEntry('net-med-001','415','SSH Default or Weak Credentials',
    'SSH service accepts default or commonly-used credential pairs discoverable by brute-force.',
    'medium','READY','hpvuln/net-ssh-weak-creds:latest',11201,'415.lab.hpvuln.in','tcp',true),
  netEntry('net-med-002','416','FTP Cleartext Credential Capture',
    'FTP authentication credentials are transmitted in plaintext and interceptable via packet capture.',
    'medium','READY','hpvuln/net-ftp-cleartext:latest',11202,'416.lab.hpvuln.in','tcp',true),
  netEntry('net-med-003','417','Telnet Cleartext Credential Capture',
    'Telnet session credentials and commands are fully visible to anyone with network access.',
    'medium','READY','hpvuln/net-telnet-cleartext:latest',11203,'417.lab.hpvuln.in','tcp',true),
  netEntry('net-med-004','418','SMB Null Session',
    'SMB server allows unauthenticated null session connections enabling share and user enumeration.',
    'medium','COMING_SOON','',11204,'418.lab.hpvuln.in','tcp',true),
  netEntry('net-med-005','419','SNMP v1/v2 Community String Brute Force',
    'SNMP service is susceptible to community string brute-force due to no lockout mechanism.',
    'medium','COMING_SOON','',11205,'419.lab.hpvuln.in','udp',true),
  netEntry('net-med-006','420','DNS Cache Poisoning',
    'DNS resolver is vulnerable to cache poisoning via birthday attack on transaction ID.',
    'medium','COMING_SOON','',11206,'420.lab.hpvuln.in','udp',true),
  netEntry('net-med-007','421','ARP Spoofing and MitM',
    'Practice ARP cache poisoning to perform a man-in-the-middle attack between two hosts.',
    'medium','COMING_SOON','',11207,'421.lab.hpvuln.in','tcp',true),
  netEntry('net-med-008','422','LLMNR and NBT-NS Poisoning',
    'Multicast name resolution protocols allow rogue hosts to respond and capture NTLMv2 hashes.',
    'medium','COMING_SOON','',11208,'422.lab.hpvuln.in','tcp',true),
  netEntry('net-med-009','423','IPSec IKE Aggressive Mode',
    'IKEv1 aggressive mode leaks the VPN group name and hash for offline cracking.',
    'medium','COMING_SOON','',11209,'423.lab.hpvuln.in','udp',true),

  // ─── High ─────────────────────────────────────────────────
  netEntry('net-high-001','424','EternalBlue SMBv1 Exploit (MS17-010)',
    'Simulate the MS17-010 SMBv1 buffer overflow vulnerability used in WannaCry/NotPetya.',
    'high','COMING_SOON','',11301,'424.lab.hpvuln.in','tcp',true),
  netEntry('net-high-002','425','MS08-067 NetAPI Buffer Overflow',
    'Classic Windows Server Service buffer overflow enabling unauthenticated remote code execution.',
    'high','COMING_SOON','',11302,'425.lab.hpvuln.in','tcp',true),
  netEntry('net-high-003','426','BlueKeep RDP Vulnerability (CVE-2019-0708)',
    'Pre-authentication RDP vulnerability enabling remote code execution without valid credentials.',
    'high','COMING_SOON','',11303,'426.lab.hpvuln.in','tcp',true),
  netEntry('net-high-004','427','SSH Private Key Theft via Exposed Configuration',
    'Misconfigured web server exposes .ssh directory allowing download of private keys.',
    'high','READY','hpvuln/net-ssh-key-theft:latest',11304,'427.lab.hpvuln.in','tcp',false),

  // ─── Critical ─────────────────────────────────────────────
  netEntry('net-crit-001','428','Network-Level Authentication Bypass to RCE',
    'Chained network authentication bypass leading to remote code execution on the target host.',
    'critical','COMING_SOON','',11401,'428.lab.hpvuln.in','tcp',true),
  netEntry('net-crit-002','429','SMB Relay Attack to Domain Admin',
    'NTLM relay attack via SMB to escalate from network access to domain administrator.',
    'critical','COMING_SOON','',11402,'429.lab.hpvuln.in','tcp',true),
];
