// ============================================================
// HPVuln — Core Type System
// Completely separate from HP Labs — no shared types
// ============================================================

export type DomainId =
  | 'web'
  | 'api'
  | 'mobile'
  | 'network'
  | 'active-directory'
  | 'cloud'
  | 'wireless'
  | 'iot'
  | 'ot-ics'
  | 'kubernetes'
  | 'containers'
  | 'hardware';

export type Severity = 'information' | 'low' | 'medium' | 'high' | 'critical';

export type TargetStatus = 'READY' | 'COMING_SOON' | 'REVIEW_REQUIRED';

export type TargetType = 'web' | 'api' | 'mobile-backend' | 'network-service' | 'tcp-service';

export type FlagValidationMode = 'hmac' | 'static-backend';

export type TargetProtocol = 'http' | 'https' | 'tcp' | 'udp';

// ─── Health Check Configuration ──────────────────────────────

export interface HealthCheckConfig {
  type: 'http' | 'tcp';
  path?: string;           // for http checks
  expectedStatus?: number; // for http checks, default 200
  timeoutMs: number;
}

// ─── Target Isolation Profile ────────────────────────────────

export interface IsolationProfile {
  networkMode: 'bridge' | 'none';
  allowOutbound: boolean;
  memoryLimitMb: number;
  cpuShares: number;
}

// ─── Target Registry Entry ───────────────────────────────────
// The canonical record for every lab target in HPVuln.
// One entry = one lab = one canonical vulnerability.

export interface TargetRegistryEntry {
  /** Unique lab identifier — matches HP Labs labId */
  labId: string;

  /** Canonical vulnerability identifier (same as labId for 1:1 mapping) */
  vulnerabilityId: string;

  /** Sequential zero-padded lab number for hostname (e.g. "001") */
  labNumber: string;

  /** Domain classification */
  domain: DomainId;

  /** Severity level */
  severity: Severity;

  /** Target application type */
  targetType: TargetType;

  /** Docker image name — empty string if COMING_SOON */
  targetImage: string;

  /** Internal container port */
  targetPort: number;

  /** Protocol */
  targetProtocol: TargetProtocol;

  /** Future production hostname (e.g. "001.lab.hpvuln.in") */
  targetHostname: string;

  /** Current implementation status */
  targetStatus: TargetStatus;

  /** Health check configuration */
  healthCheck: HealthCheckConfig;

  /** Flag validation strategy */
  flagValidationMode: FlagValidationMode;

  /** Container isolation configuration */
  isolationProfile: IsolationProfile;

  /** Human-readable vulnerability name */
  name: string;

  /** One or two sentence description */
  shortDescription: string;
}

// ─── Lab Session ─────────────────────────────────────────────

export type SessionStatus = 'provisioning' | 'running' | 'stopped' | 'expired' | 'error';

export interface LabSession {
  sessionId: string;
  labId: string;
  userId: string;
  targetContainerId?: string;
  targetNetworkId?: string;
  targetPort?: number;
  targetHost?: string;
  startedAt: Date;
  expiresAt: Date;
  status: SessionStatus;
}

// ─── Provisioning ────────────────────────────────────────────

export interface ProvisionResult {
  success: boolean;
  sessionId?: string;
  targetHost?: string;
  targetPort?: number;
  expiresAt?: Date;
  error?: string;
}

// ─── Flag Validation ─────────────────────────────────────────

export interface FlagValidationRequest {
  flag: string;
  sessionToken: string;
}

export interface FlagValidationResult {
  valid: boolean;
  message?: string;
}

// ─── Health Check ────────────────────────────────────────────

export interface HealthCheckResult {
  labId: string;
  healthy: boolean;
  responseTimeMs?: number;
  error?: string;
  checkedAt: Date;
}

// ─── Session Token Payload (from HP Labs JWT) ─────────────────

export interface SessionTokenPayload {
  sessionId: string;
  userId: string;
  labId: string;
  iat?: number;
  exp?: number;
}

// ─── API Request/Response Types ──────────────────────────────

export interface StartLabRequest {
  labId: string;
  sessionToken: string;
}

export interface StopLabRequest {
  sessionToken: string;
}

export interface SubmitFlagRequest {
  flag: string;
  sessionToken: string;
}

export interface CatalogueFilter {
  domain?: DomainId;
  severity?: Severity;
  status?: TargetStatus;
}

export interface CatalogueResponse {
  total: number;
  entries: TargetRegistryEntry[];
}

export interface LabStatusResponse {
  sessionId: string;
  labId: string;
  status: SessionStatus;
  targetHost?: string;
  targetPort?: number;
  targetProtocol?: TargetProtocol;
  expiresAt?: Date;
  healthy?: boolean;
}

// ─── Default Isolation Profiles ──────────────────────────────

export const DEFAULT_WEB_ISOLATION: IsolationProfile = {
  networkMode: 'bridge',
  allowOutbound: false,
  memoryLimitMb: 128,
  cpuShares: 256,
};

export const DEFAULT_NETWORK_ISOLATION: IsolationProfile = {
  networkMode: 'bridge',
  allowOutbound: false,
  memoryLimitMb: 64,
  cpuShares: 128,
};

// ─── Default Health Checks ───────────────────────────────────

export const DEFAULT_HTTP_HEALTH_CHECK: HealthCheckConfig = {
  type: 'http',
  path: '/health',
  expectedStatus: 200,
  timeoutMs: 5000,
};

export const DEFAULT_TCP_HEALTH_CHECK: HealthCheckConfig = {
  type: 'tcp',
  timeoutMs: 5000,
};
