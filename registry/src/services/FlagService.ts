import crypto from 'crypto';

// ============================================================
// HPVuln — Flag Service
// HMAC-SHA256 flag generation + constant-time validation
// Flags are never hardcoded — generated per session
// ============================================================

const FLAG_PREFIX = 'FLAG';

export class FlagService {
  private readonly secret: Buffer;

  constructor() {
    const secretStr = process.env.HPVULN_FLAG_SECRET;
    if (!secretStr || secretStr.length < 16) {
      throw new Error(
        'HPVULN_FLAG_SECRET environment variable is required and must be at least 16 characters. ' +
        'Set this in your .env file. This secret must be shared with HP Labs for flag validation.'
      );
    }
    this.secret = Buffer.from(secretStr, 'utf8');
  }

  /**
   * Generate a deterministic flag for a specific lab + session combination.
   * Format: FLAG{LABID_UPPER_<8hexchars>}
   *
   * The flag is the same for the same (labId, sessionId) pair.
   * Random strings will NOT match — backend validation always required.
   */
  generateFlag(labId: string, sessionId: string): string {
    const input = `${labId}:${sessionId}`;
    const hmac = crypto.createHmac('sha256', this.secret);
    hmac.update(input);
    const digest = hmac.digest('hex');
    const truncated = digest.substring(0, 16); // 16 hex chars = 8 bytes

    // Format labId: replace dashes with underscores, uppercase
    const labPart = labId.replace(/-/g, '_').toUpperCase();

    return `${FLAG_PREFIX}{${labPart}_${truncated}}`;
  }

  /**
   * Validate a submitted flag against the expected flag.
   * Uses constant-time comparison to prevent timing attacks.
   */
  validateFlag(labId: string, sessionId: string, submittedFlag: string): boolean {
    const expectedFlag = this.generateFlag(labId, sessionId);

    // Constant-time comparison — prevents timing oracle attacks
    const expectedBuf = Buffer.from(expectedFlag, 'utf8');
    const submittedBuf = Buffer.from(submittedFlag, 'utf8');

    if (expectedBuf.length !== submittedBuf.length) {
      // Still do a dummy comparison to avoid length-based timing leak
      crypto.timingSafeEqual(expectedBuf, expectedBuf);
      return false;
    }

    return crypto.timingSafeEqual(expectedBuf, submittedBuf);
  }
}

// Singleton — initialized once on server start
let _instance: FlagService | null = null;

export function getFlagService(): FlagService {
  if (!_instance) {
    _instance = new FlagService();
  }
  return _instance;
}
