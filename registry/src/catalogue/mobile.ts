// ============================================================
// HPVuln — Mobile Pentesting Target Catalogue
// 22 vulnerability targets — READY + COMING_SOON
// ============================================================

import type { TargetRegistryEntry } from '../types';

const ISO = { networkMode: 'bridge' as const, allowOutbound: false, memoryLimitMb: 128, cpuShares: 256 };
const HC  = { type: 'http' as const, path: '/health', expectedStatus: 200, timeoutMs: 5000 };
const FM  = 'hmac' as const;

function e(
  labId: string, labNumber: string, name: string, shortDescription: string,
  severity: TargetRegistryEntry['severity'],
  targetStatus: TargetRegistryEntry['targetStatus'],
  targetImage: string,
  targetPort: number,
  targetHostname: string
): TargetRegistryEntry {
  return {
    labId,
    vulnerabilityId: labId,
    labNumber,
    name,
    shortDescription,
    domain: 'mobile',
    severity,
    targetType: 'mobile-backend',
    targetStatus,
    targetImage,
    targetPort,
    targetProtocol: 'http',
    targetHostname,
    healthCheck: HC,
    flagValidationMode: FM,
    isolationProfile: ISO,
  };
}

export const MOBILE_TARGETS: TargetRegistryEntry[] = [

  // ─── Information ──────────────────────────────────────────
  e('mob-info-001','300','App Transport Security Bypass (iOS)',
    'iOS app disables ATS, allowing connections to arbitrary HTTP endpoints without TLS validation.',
    'information','COMING_SOON','',10001,'300.lab.hpvuln.in'),
  e('mob-info-002','301','Android Backup Enabled',
    'Android app backup is enabled, allowing adb backup to extract application data without root.',
    'information','COMING_SOON','',10002,'301.lab.hpvuln.in'),
  e('mob-info-003','302','Sensitive Data in Android Logs',
    'The mobile app backend logs sensitive tokens and user data to stdout, readable via adb logcat.',
    'information','READY','hpvuln/mob-android-logs:latest',10003,'302.lab.hpvuln.in'),
  e('mob-info-004','303','API Key Hardcoded in APK',
    'A hardcoded API key found in APK resources grants access to backend services.',
    'information','READY','hpvuln/mob-hardcoded-key:latest',10004,'303.lab.hpvuln.in'),
  e('mob-info-005','304','Debug Build Shipped in Production',
    'Production APK compiled with debug flags, exposing internal debug endpoints and verbose logging.',
    'information','COMING_SOON','',10005,'304.lab.hpvuln.in'),

  // ─── Low ──────────────────────────────────────────────────
  e('mob-low-001','305','Insecure Data Storage — SharedPreferences Plaintext',
    'App stores authentication tokens and sensitive data in Android SharedPreferences without encryption.',
    'low','READY','hpvuln/mob-insecure-storage:latest',10101,'305.lab.hpvuln.in'),
  e('mob-low-002','306','Insecure Data Storage — SQLite Database Plaintext',
    'Application stores sensitive user data in an unencrypted SQLite database accessible on rooted devices.',
    'low','COMING_SOON','',10102,'306.lab.hpvuln.in'),
  e('mob-low-003','307','Insecure Data Storage — External Storage',
    'App writes sensitive files to external storage (/sdcard/) which is readable by any app with storage permission.',
    'low','COMING_SOON','',10103,'307.lab.hpvuln.in'),
  e('mob-low-004','308','Sensitive Data in Clipboard',
    'App copies sensitive data (passwords, tokens) to the clipboard without wiping it after use.',
    'low','COMING_SOON','',10104,'308.lab.hpvuln.in'),
  e('mob-low-005','309','Screen Capture Not Disabled on Sensitive Views',
    'Sensitive screens do not set FLAG_SECURE, allowing screenshots and screen recording of private data.',
    'low','COMING_SOON','',10105,'309.lab.hpvuln.in'),

  // ─── Medium ───────────────────────────────────────────────
  e('mob-med-001','310','SSL Certificate Pinning Bypass',
    'Mobile app implements certificate pinning that can be bypassed with Frida or apk patching.',
    'medium','READY','hpvuln/mob-ssl-pinning:latest',10201,'310.lab.hpvuln.in'),
  e('mob-med-002','311','Insecure Network Communication (HTTP)',
    'App communicates with backend over unencrypted HTTP, allowing traffic interception without cert pinning bypass.',
    'medium','READY','hpvuln/mob-http-cleartext:latest',10202,'311.lab.hpvuln.in'),
  e('mob-med-003','312','Weak Cryptography — AES-ECB Mode',
    'App uses AES-ECB encryption mode which reveals patterns in encrypted data, enabling partial decryption.',
    'medium','READY','hpvuln/mob-weak-crypto:latest',10203,'312.lab.hpvuln.in'),
  e('mob-med-004','313','Improper Authentication — Token Leakage in Response',
    'Authentication token is leaked in an HTTP response header or body field that should not include it.',
    'medium','COMING_SOON','',10204,'313.lab.hpvuln.in'),
  e('mob-med-005','314','Deep Link Injection',
    'App processes deep link URL parameters without validation, enabling injection into internal navigation.',
    'medium','READY','hpvuln/mob-deeplink-injection:latest',10205,'314.lab.hpvuln.in'),
  e('mob-med-006','315','WebView JavaScript Interface Injection',
    'Android WebView exposes a JavaScript interface without input validation, enabling JS-to-native injection.',
    'medium','COMING_SOON','',10206,'315.lab.hpvuln.in'),
  e('mob-med-007','316','Intent Redirection',
    'App processes implicit intents from external apps without validation, enabling intent redirection attacks.',
    'medium','COMING_SOON','',10207,'316.lab.hpvuln.in'),
  e('mob-med-008','317','IPC Abuse via Exported Broadcast Receiver',
    'An exported broadcast receiver processes actions without permission checks, exploitable by any app.',
    'medium','COMING_SOON','',10208,'317.lab.hpvuln.in'),

  // ─── High ─────────────────────────────────────────────────
  e('mob-high-001','318','Root Detection Bypass',
    'App root detection can be bypassed with Frida hooks, enabling further tampering on rooted devices.',
    'high','COMING_SOON','',10301,'318.lab.hpvuln.in'),
  e('mob-high-002','319','Biometric Authentication Bypass',
    'Biometric authentication implementation can be bypassed by hooking the authentication callback.',
    'high','COMING_SOON','',10302,'319.lab.hpvuln.in'),
  e('mob-high-003','320','Memory Corruption via Native Code',
    'Native library processes user input without bounds checking, resulting in memory corruption.',
    'high','COMING_SOON','',10303,'320.lab.hpvuln.in'),

  // ─── Critical ─────────────────────────────────────────────
  e('mob-crit-001','321','Full Account Takeover via Token Extraction',
    'Combination of insecure storage and weak authentication enables extraction and replay of admin tokens.',
    'critical','COMING_SOON','',10401,'321.lab.hpvuln.in'),
];
