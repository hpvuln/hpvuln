import jwt from 'jsonwebtoken';
import type { SessionTokenPayload } from '../types';

// ============================================================
// HPVuln — Session Validator
// Validates HP Labs session tokens (JWT HS256)
// HPVuln never stores HP Labs passwords or user secrets
// ============================================================

export interface ValidationResult {
  valid: boolean;
  sessionId?: string;
  userId?: string;
  labId?: string;
  error?: string;
}

export class SessionValidator {
  private readonly jwtSecret: string;
  private readonly isDevelopment: boolean;

  constructor() {
    this.jwtSecret = process.env.HPVULN_SESSION_SECRET ?? '';
    this.isDevelopment = process.env.NODE_ENV !== 'production';

    if (!this.jwtSecret && !this.isDevelopment) {
      throw new Error(
        'HPVULN_SESSION_SECRET is required in production mode. ' +
        'This JWT secret must be shared between HP Labs and HPVuln.'
      );
    }
  }

  /**
   * Validate an HP Labs session token.
   *
   * Accepts:
   * 1. A signed JWT (HS256) in production and development
   * 2. A test token format "test:<userId>:<labId>" in development only
   *    (for local testing without a full HP Labs instance)
   *
   * No error details are leaked in the response.
   */
  validate(token: string): ValidationResult {
    if (!token || token.trim() === '') {
      return { valid: false };
    }

    // Development-only test token format: "test:<userId>:<labId>"
    if (this.isDevelopment && token.startsWith('test:')) {
      return this.validateTestToken(token);
    }

    return this.validateJwt(token);
  }

  private validateTestToken(token: string): ValidationResult {
    const parts = token.split(':');
    if (parts.length !== 3) {
      return {
        valid: false,
        error: 'Invalid test token format. Expected: test:<userId>:<labId>',
      };
    }

    const [, userId, labId] = parts;
    if (!userId || !labId) {
      return { valid: false };
    }

    // Generate a deterministic sessionId for test tokens
    const sessionId = `test-session-${userId}-${labId}`;

    return { valid: true, sessionId, userId, labId };
  }

  private validateJwt(token: string): ValidationResult {
    if (!this.jwtSecret) {
      // In development without a JWT secret, reject JWT tokens
      return {
        valid: false,
        error: 'HPVULN_SESSION_SECRET not configured. Use test token format in development.',
      };
    }

    try {
      const decoded = jwt.verify(token, this.jwtSecret, {
        algorithms: ['HS256'],
      }) as SessionTokenPayload;

      if (!decoded.sessionId || !decoded.userId || !decoded.labId) {
        return { valid: false };
      }

      return {
        valid: true,
        sessionId: decoded.sessionId,
        userId: decoded.userId,
        labId: decoded.labId,
      };
    } catch {
      // JWT verification failed — do not leak error details
      return { valid: false };
    }
  }
}

// Singleton
let _instance: SessionValidator | null = null;

export function getSessionValidator(): SessionValidator {
  if (!_instance) {
    _instance = new SessionValidator();
  }
  return _instance;
}
