import { Router, Request, Response } from 'express';
import { getAllTargets, getTargetByLabId } from '../catalogue';
import type { CatalogueFilter, DomainId, Severity, TargetStatus } from '../types';

// ============================================================
// HPVuln — Catalogue Routes
// GET /api/catalogue      — full target catalogue (filterable)
// GET /api/catalogue/:id  — single target by labId
// ============================================================

const router = Router();

/**
 * GET /api/catalogue
 * Returns the full vulnerability target catalogue.
 * Supports filtering via query params: domain, severity, status
 *
 * This is the canonical source of truth for what HPVuln provides.
 * HP Labs reads this to display the lab list.
 */
router.get('/', (req: Request, res: Response) => {
  const filter: CatalogueFilter = {};

  if (req.query.domain) {
    filter.domain = req.query.domain as DomainId;
  }
  if (req.query.severity) {
    filter.severity = req.query.severity as Severity;
  }
  if (req.query.status) {
    filter.status = req.query.status as TargetStatus;
  }

  let entries = getAllTargets();

  if (filter.domain) {
    entries = entries.filter((e) => e.domain === filter.domain);
  }
  if (filter.severity) {
    entries = entries.filter((e) => e.severity === filter.severity);
  }
  if (filter.status) {
    entries = entries.filter((e) => e.targetStatus === filter.status);
  }

  res.json({
    total: entries.length,
    filters: filter,
    entries,
  });
});

/**
 * GET /api/catalogue/summary
 * Returns counts by domain, severity, and status.
 */
router.get('/summary', (_req: Request, res: Response) => {
  const all = getAllTargets();

  const byDomain: Record<string, number> = {};
  const bySeverity: Record<string, number> = {};
  const byStatus: Record<string, number> = {};

  for (const entry of all) {
    byDomain[entry.domain] = (byDomain[entry.domain] ?? 0) + 1;
    bySeverity[entry.severity] = (bySeverity[entry.severity] ?? 0) + 1;
    byStatus[entry.targetStatus] = (byStatus[entry.targetStatus] ?? 0) + 1;
  }

  res.json({
    total: all.length,
    byDomain,
    bySeverity,
    byStatus,
  });
});

/**
 * GET /api/catalogue/:labId
 * Returns a single target entry by labId.
 */
router.get('/:labId', (req: Request, res: Response) => {
  const { labId } = req.params;
  const entry = getTargetByLabId(labId);

  if (!entry) {
    return res.status(404).json({
      error: 'Lab not found',
      labId,
    });
  }

  return res.json(entry);
});

export default router;
