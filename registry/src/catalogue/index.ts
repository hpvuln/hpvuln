// ============================================================
// HPVuln — Catalogue Aggregator
// Combines all domain catalogues into a single ALL_TARGETS array.
// This is the canonical source of truth queried by the registry API.
// ============================================================

import type { TargetRegistryEntry, DomainId, Severity, TargetStatus } from '../types';
import { WEB_TARGETS } from './web';
import { API_TARGETS } from './api';
import { MOBILE_TARGETS } from './mobile';
import { NETWORK_TARGETS } from './network';

export { WEB_TARGETS } from './web';
export { API_TARGETS } from './api';
export { MOBILE_TARGETS } from './mobile';
export { NETWORK_TARGETS } from './network';

export const ALL_TARGETS: TargetRegistryEntry[] = [
  ...WEB_TARGETS,
  ...API_TARGETS,
  ...MOBILE_TARGETS,
  ...NETWORK_TARGETS,
];

// ─── Lookup helpers ───────────────────────────────────────────

export function getAllTargets(): TargetRegistryEntry[] {
  return ALL_TARGETS;
}

export function getTargetByLabId(labId: string): TargetRegistryEntry | undefined {
  return ALL_TARGETS.find((t) => t.labId === labId);
}

export function getTargetsByDomain(domain: DomainId): TargetRegistryEntry[] {
  return ALL_TARGETS.filter((t) => t.domain === domain);
}

export function getTargetsBySeverity(severity: Severity): TargetRegistryEntry[] {
  return ALL_TARGETS.filter((t) => t.severity === severity);
}

export function getTargetsByStatus(status: TargetStatus): TargetRegistryEntry[] {
  return ALL_TARGETS.filter((t) => t.targetStatus === status);
}

export function getCatalogueSummary() {
  const byDomain: Record<string, number> = {};
  const bySeverity: Record<string, number> = {};
  const byStatus: Record<string, number> = {};

  for (const t of ALL_TARGETS) {
    byDomain[t.domain] = (byDomain[t.domain] ?? 0) + 1;
    bySeverity[t.severity] = (bySeverity[t.severity] ?? 0) + 1;
    byStatus[t.targetStatus] = (byStatus[t.targetStatus] ?? 0) + 1;
  }

  return {
    total: ALL_TARGETS.length,
    byDomain,
    bySeverity,
    byStatus,
    readyCount: byStatus['READY'] ?? 0,
    comingSoonCount: byStatus['COMING_SOON'] ?? 0,
    reviewRequiredCount: byStatus['REVIEW_REQUIRED'] ?? 0,
  };
}
