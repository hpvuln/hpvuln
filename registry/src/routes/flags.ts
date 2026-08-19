import { Router, Request, Response } from 'express';
import rateLimit from 'express-rate-limit';
import { getSessionValidator } from '../services/SessionValidator';
import { getFlagService } from '../services/FlagService';
import { getTargetByLabId } from '../catalogue';

// ============================================================
// HPVuln — Flag Validation Routes
// POST /api/flags/:labId/validate
//
// HP Labs calls this endpoint to validate a student's submitted flag.
// - Session token validated (no HP Labs passwords stored here)
// - Flag validated via constant-time HMAC comparison
// - Random strings are NEVER accepted
// - Max 10 attempts per session per lab per 15 minutes
// ============================================================

const router = Router();

// Strict rate limiting on flag submission
const flagRateLimiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 10,
  keyGenerator: (req) => {
    // Rate limit by session token + labId combination
    const token = (req.body?.sessionToken ?? '') as string;
    return `${req.params.labId}:${token.substring(0, 32)}`;
  },
  message: {
    valid: false,
    error: 'Too many flag submission attempts. Please wait before trying again.',
  },
  standardHeaders: true,
  legacyHeaders: false,
});

/**
 * POST /api/flags/:labId/validate
 *
 * Body: { flag: string, sessionToken: string }
 * Returns: { valid: boolean }
 *
 * Deliberately returns minimal information to prevent oracle attacks.
 * Only { valid: true } or { valid: false } — no hints about why.
 */
router.post('/:labId/validate', flagRateLimiter, async (req: Request, res: Response) => {
  const { labId } = req.params;
  const { flag, sessionToken } = req.body;

  // Basic input validation
  if (!flag || typeof flag !== 'string') {
    return res.status(400).json({ valid: false, error: 'flag is required' });
  }
  if (!sessionToken || typeof sessionToken !== 'string') {
    return res.status(400).json({ valid: false, error: 'sessionToken is required' });
  }

  // Verify session token from HP Labs
  const validator = getSessionValidator();
  const tokenResult = validator.validate(sessionToken);

  if (!tokenResult.valid || !tokenResult.sessionId) {
    return res.status(401).json({ valid: false });
  }

  // Check the lab exists
  const entry = getTargetByLabId(labId);
  if (!entry) {
    return res.status(404).json({ valid: false, error: 'Lab not found' });
  }

  // Check the lab is not COMING_SOON
  if (entry.targetStatus !== 'READY') {
    return res.status(403).json({
      valid: false,
      error: 'This lab is not currently active.',
    });
  }

  // Validate the flag using HMAC constant-time comparison
  const flagService = getFlagService();
  const isValid = flagService.validateFlag(labId, tokenResult.sessionId, flag);

  // Return ONLY valid: true/false — no other info to prevent oracle attacks
  return res.json({ valid: isValid });
});

export default router;
