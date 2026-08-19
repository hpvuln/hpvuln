import { Router, Request, Response } from 'express';
import { v4 as uuidv4 } from 'uuid';
import { getTargetByLabId } from '../catalogue';
import { getSessionValidator } from '../services/SessionValidator';
import { getLabProvisioner } from '../services/LabProvisioner';
import { getHealthChecker } from '../services/HealthChecker';
import type { LabSession, StartLabRequest } from '../types';

// ============================================================
// HPVuln — Lab Lifecycle Routes
// POST /api/labs/start          — provision a lab for a session
// GET  /api/labs/:sessionId/status — check session health
// POST /api/labs/:sessionId/stop   — deprovision lab
// ============================================================

const router = Router();

/**
 * POST /api/labs/start
 *
 * Called by HP Labs when a student activates a lab.
 * Provisions an isolated Docker container for the session.
 *
 * Body: { labId: string, sessionToken: string }
 * Returns: { success, sessionId, targetHost, targetPort, expiresAt }
 */
router.post('/start', async (req: Request, res: Response) => {
  const { labId, sessionToken }: StartLabRequest = req.body;

  if (!labId || !sessionToken) {
    return res.status(400).json({ error: 'labId and sessionToken are required' });
  }

  // 1. Validate session token from HP Labs
  const validator = getSessionValidator();
  const tokenResult = validator.validate(sessionToken);

  if (!tokenResult.valid) {
    return res.status(401).json({ error: 'Invalid session token' });
  }

  // 2. Look up target in catalogue
  const entry = getTargetByLabId(labId);
  if (!entry) {
    return res.status(404).json({ error: 'Lab not found', labId });
  }

  // 3. Check if target is available
  if (entry.targetStatus === 'COMING_SOON') {
    return res.status(403).json({
      error: 'This lab is coming soon and cannot be activated yet.',
      labId,
      targetStatus: entry.targetStatus,
    });
  }

  if (entry.targetStatus === 'REVIEW_REQUIRED') {
    return res.status(403).json({
      error: 'This lab is under review and not currently available.',
      labId,
      targetStatus: entry.targetStatus,
    });
  }

  // 4. Build session object
  const sessionId = tokenResult.sessionId ?? uuidv4();
  const now = new Date();
  const ttlMinutes = parseInt(process.env.LAB_SESSION_TTL_MINUTES ?? '120', 10);

  const session: LabSession = {
    sessionId,
    labId,
    userId: tokenResult.userId ?? 'unknown',
    startedAt: now,
    expiresAt: new Date(now.getTime() + ttlMinutes * 60 * 1000),
    status: 'provisioning',
  };

  // 5. Provision the container
  const provisioner = getLabProvisioner();
  const result = await provisioner.provision(entry, session);

  if (!result.success) {
    return res.status(500).json({
      error: result.error ?? 'Failed to start lab. Please try again.',
    });
  }

  return res.status(201).json({
    success: true,
    sessionId: result.sessionId,
    labId,
    targetHost: result.targetHost,
    targetPort: result.targetPort,
    targetProtocol: entry.targetProtocol,
    expiresAt: result.expiresAt,
    hint: 'Connect to the target using Burp Suite, curl, or your preferred tool. Investigate manually.',
  });
});

/**
 * GET /api/labs/:sessionId/status
 *
 * Returns the current status and health of a running lab session.
 */
router.get('/:sessionId/status', async (req: Request, res: Response) => {
  const { sessionId } = req.params;
  const provisioner = getLabProvisioner();
  const activeSession = provisioner.getActiveSession(sessionId);

  if (!activeSession) {
    return res.status(404).json({
      error: 'Session not found or already stopped.',
      sessionId,
    });
  }

  const containerStatus = await provisioner.getContainerStatus(sessionId);

  // Health check if running
  let healthy = false;
  let responseTimeMs: number | undefined;

  if (containerStatus === 'running') {
    const entry = getTargetByLabId(activeSession.labId);
    if (entry) {
      const checker = getHealthChecker();
      const result = await checker.checkTarget(entry, activeSession.hostPort);
      healthy = result.healthy;
      responseTimeMs = result.responseTimeMs;
    }
  }

  return res.json({
    sessionId,
    labId: activeSession.labId,
    containerStatus,
    healthy,
    responseTimeMs,
    targetHost: 'localhost',
    targetPort: activeSession.hostPort,
    expiresAt: activeSession.expiresAt,
  });
});

/**
 * POST /api/labs/:sessionId/stop
 *
 * Called by HP Labs when a student exits a lab or session expires.
 * Tears down the container and isolated network.
 */
router.post('/:sessionId/stop', async (req: Request, res: Response) => {
  const { sessionId } = req.params;
  const { sessionToken } = req.body;

  if (!sessionToken) {
    return res.status(400).json({ error: 'sessionToken is required' });
  }

  const validator = getSessionValidator();
  const tokenResult = validator.validate(sessionToken);

  if (!tokenResult.valid) {
    return res.status(401).json({ error: 'Invalid session token' });
  }

  const provisioner = getLabProvisioner();
  await provisioner.deprovision(sessionId);

  return res.json({
    success: true,
    message: 'Lab session stopped and resources cleaned up.',
    sessionId,
  });
});

export default router;
