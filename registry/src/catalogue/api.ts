// ============================================================
// HPVuln — API Pentesting Target Catalogue
// 33 vulnerability targets — READY + COMING_SOON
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
    domain: 'api',
    severity,
    targetType: 'api',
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

export const API_TARGETS: TargetRegistryEntry[] = [

  // ─── Information ──────────────────────────────────────────
  e('api-info-001','200','API Endpoint Enumeration',
    'Enumerate undocumented API endpoints by fuzzing common paths and HTTP methods.',
    'information','READY','hpvuln/api-endpoint-enum:latest',9001,'200.lab.hpvuln.in'),
  e('api-info-002','201','API Schema / OpenAPI Disclosure',
    'The API exposes its OpenAPI/Swagger schema publicly, revealing all endpoints and parameters.',
    'information','READY','hpvuln/api-schema-disclosure:latest',9002,'201.lab.hpvuln.in'),
  e('api-info-003','202','API Version Disclosure',
    'Server responses reveal internal API version numbers, aiding targeted attacks.',
    'information','READY','hpvuln/api-version-disclosure:latest',9003,'202.lab.hpvuln.in'),
  e('api-info-004','203','API Key in URL',
    'API authentication key is passed as a URL query parameter, exposing it in server logs and browser history.',
    'information','READY','hpvuln/api-key-in-url:latest',9004,'203.lab.hpvuln.in'),
  e('api-info-005','204','GraphQL Introspection Enabled',
    'GraphQL introspection is enabled in production, exposing the full schema including sensitive types and mutations.',
    'information','READY','hpvuln/api-graphql-introspection:latest',9005,'204.lab.hpvuln.in'),
  e('api-info-006','205','gRPC Reflection Enabled',
    'gRPC server reflection is enabled, allowing enumeration of all exposed services and methods.',
    'information','COMING_SOON','',9006,'205.lab.hpvuln.in'),

  // ─── Low ──────────────────────────────────────────────────
  e('api-low-001','206','BOLA — Broken Object Level Authorization',
    'API endpoints fail to verify object ownership, allowing any authenticated user to access any object by ID.',
    'low','READY','hpvuln/api-bola:latest',9101,'206.lab.hpvuln.in'),
  e('api-low-002','207','IDOR in REST API (Numeric ID)',
    'Numeric sequential IDs in REST API endpoints allow horizontal access to other users\' resources.',
    'low','READY','hpvuln/api-idor-numeric:latest',9102,'207.lab.hpvuln.in'),
  e('api-low-003','208','Verbose API Error Messages',
    'API returns detailed stack traces and internal error messages that aid reconnaissance.',
    'low','READY','hpvuln/api-verbose-errors:latest',9103,'208.lab.hpvuln.in'),
  e('api-low-004','209','Missing API Rate Limiting',
    'API endpoints have no rate limiting, enabling brute-force, credential stuffing, and enumeration attacks.',
    'low','READY','hpvuln/api-no-rate-limit:latest',9104,'209.lab.hpvuln.in'),
  e('api-low-005','210','API Key Authentication via GET Parameter',
    'API accepts credentials in URL GET parameters rather than Authorization headers.',
    'low','COMING_SOON','',9105,'210.lab.hpvuln.in'),

  // ─── Medium ───────────────────────────────────────────────
  e('api-med-001','211','JWT Authentication Bypass — Weak Secret',
    'JWT tokens are signed with a weak guessable HS256 secret that can be brute-forced offline.',
    'medium','READY','hpvuln/api-jwt-weak-secret:latest',9201,'211.lab.hpvuln.in'),
  e('api-med-002','212','JWT Authentication Bypass — Algorithm None',
    'JWT validation accepts tokens with alg=none, allowing signature bypass without a secret.',
    'medium','READY','hpvuln/api-jwt-alg-none:latest',9202,'212.lab.hpvuln.in'),
  e('api-med-003','213','JWT kid Header SQL Injection',
    'The JWT kid header value is incorporated into a SQL query unsafely, enabling SQL injection to forge signatures.',
    'medium','READY','hpvuln/api-jwt-kid-sqli:latest',9203,'213.lab.hpvuln.in'),
  e('api-med-004','214','JWT kid Header Path Traversal',
    'JWT kid header used to load secret key from filesystem without sanitization, enabling path traversal.',
    'medium','COMING_SOON','',9204,'214.lab.hpvuln.in'),
  e('api-med-005','215','Mass Assignment via Extra JSON Fields',
    'API accepts unexpected fields in JSON request body and applies them directly to internal objects.',
    'medium','READY','hpvuln/api-mass-assignment:latest',9205,'215.lab.hpvuln.in'),
  e('api-med-006','216','BFLA — Broken Function Level Authorization',
    'Admin-only API functions lack authorization checks, accessible to regular authenticated users.',
    'medium','READY','hpvuln/api-bfla:latest',9206,'216.lab.hpvuln.in'),
  e('api-med-007','217','GraphQL BOLA — Object Access via Query',
    'GraphQL queries allow accessing any user\'s private data by supplying an arbitrary user ID.',
    'medium','READY','hpvuln/api-graphql-bola:latest',9207,'217.lab.hpvuln.in'),
  e('api-med-008','218','GraphQL Mutation Injection',
    'GraphQL mutation inputs are not validated, enabling injection attacks through mutation arguments.',
    'medium','COMING_SOON','',9208,'218.lab.hpvuln.in'),
  e('api-med-009','219','GraphQL DoS via Deeply Nested Query',
    'GraphQL endpoint has no query depth limiting, enabling resource exhaustion via deeply nested queries.',
    'medium','COMING_SOON','',9209,'219.lab.hpvuln.in'),
  e('api-med-010','220','SSRF via API URL Parameter',
    'API endpoint fetches content from a user-supplied URL without validation, enabling Server-Side Request Forgery.',
    'medium','READY','hpvuln/api-ssrf:latest',9210,'220.lab.hpvuln.in'),
  e('api-med-011','221','SQL Injection via JSON Body',
    'API accepts JSON body with SQL-injectable fields that are concatenated directly into database queries.',
    'medium','READY','hpvuln/api-sqli-json:latest',9211,'221.lab.hpvuln.in'),
  e('api-med-012','222','OAuth Misconfigured — Open Redirect in Callback',
    'OAuth redirect_uri parameter is not validated, enabling interception of authorization codes via open redirect.',
    'medium','COMING_SOON','',9212,'222.lab.hpvuln.in'),
  e('api-med-013','223','API Key Reuse — No Scope Enforcement',
    'API keys grant access to all endpoints regardless of the scope they were issued for.',
    'medium','COMING_SOON','',9213,'223.lab.hpvuln.in'),
  e('api-med-014','224','IDOR via UUID (Predictable UUIDv1)',
    'UUIDv1 identifiers are time-based and partially predictable, enabling enumeration of resources.',
    'medium','COMING_SOON','',9214,'224.lab.hpvuln.in'),
  e('api-med-015','225','Missing Authentication on Sensitive Endpoint',
    'A sensitive API endpoint that should require authentication accepts requests without any token.',
    'medium','READY','hpvuln/api-missing-auth:latest',9215,'225.lab.hpvuln.in'),

  // ─── High ─────────────────────────────────────────────────
  e('api-high-001','226','API Authorization Bypass — Admin Privilege Escalation',
    'A flaw in authorization logic allows a regular user to access admin-level API endpoints.',
    'high','READY','hpvuln/api-privesc-admin:latest',9301,'226.lab.hpvuln.in'),
  e('api-high-002','227','Mass Assignment — Role Escalation to Admin',
    'Including role=admin in a registration or update request directly escalates privileges due to mass assignment.',
    'high','READY','hpvuln/api-mass-assign-admin:latest',9302,'227.lab.hpvuln.in'),
  e('api-high-003','228','GraphQL Unauthorized Mutation',
    'Admin-only GraphQL mutations lack authorization checks, accessible to any authenticated user.',
    'high','COMING_SOON','',9303,'228.lab.hpvuln.in'),
  e('api-high-004','229','API Injection — Command Injection via JSON',
    'API processes user-supplied JSON fields in shell commands, enabling OS command injection.',
    'high','COMING_SOON','',9304,'229.lab.hpvuln.in'),
  e('api-high-005','230','BOLA — Horizontal Privilege Escalation Plus Data Leak',
    'BOLA combined with sensitive data exposure allows extracting private data across all user accounts.',
    'high','COMING_SOON','',9305,'230.lab.hpvuln.in'),

  // ─── Critical ─────────────────────────────────────────────
  e('api-crit-001','231','Full Account Takeover via BOLA and JWT Forgery',
    'Chained BOLA and JWT algorithm confusion results in complete account takeover for any user.',
    'critical','COMING_SOON','',9401,'231.lab.hpvuln.in'),
  e('api-crit-002','232','API RCE via Mass Assignment and Command Injection',
    'Mass assignment sets an internal command template field that is later executed, resulting in RCE.',
    'critical','COMING_SOON','',9402,'232.lab.hpvuln.in'),
];
