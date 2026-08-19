import net from 'net';
import type { TargetRegistryEntry, HealthCheckResult } from '../types';

// ============================================================
// HPVuln — Health Checker
// Verifies that running lab containers are actually reachable
// Marks containers unhealthy if they stop responding
// ============================================================

export class HealthChecker {
  /**
   * Check if a specific target is healthy at the given host port.
   */
  async checkTarget(
    entry: TargetRegistryEntry,
    hostPort: number
  ): Promise<HealthCheckResult> {
    const start = Date.now();

    try {
      if (entry.healthCheck.type === 'http') {
        return await this.httpCheck(entry, hostPort, start);
      } else {
        return await this.tcpCheck(entry, hostPort, start);
      }
    } catch (error) {
      return {
        labId: entry.labId,
        healthy: false,
        error: error instanceof Error ? error.message : 'Unknown error',
        checkedAt: new Date(),
      };
    }
  }

  private async httpCheck(
    entry: TargetRegistryEntry,
    hostPort: number,
    startTime: number
  ): Promise<HealthCheckResult> {
    const path = entry.healthCheck.path ?? '/health';
    const expectedStatus = entry.healthCheck.expectedStatus ?? 200;
    const timeout = entry.healthCheck.timeoutMs;
    const url = `http://localhost:${hostPort}${path}`;

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeout);

    try {
      const response = await fetch(url, {
        signal: controller.signal,
        headers: { 'User-Agent': 'HPVuln-HealthChecker/1.0' },
      });

      clearTimeout(timer);
      const responseTimeMs = Date.now() - startTime;
      const healthy = response.status === expectedStatus;

      return {
        labId: entry.labId,
        healthy,
        responseTimeMs,
        error: healthy ? undefined : `Expected status ${expectedStatus}, got ${response.status}`,
        checkedAt: new Date(),
      };
    } catch (error) {
      clearTimeout(timer);
      return {
        labId: entry.labId,
        healthy: false,
        responseTimeMs: Date.now() - startTime,
        error: error instanceof Error ? error.message : 'Request failed',
        checkedAt: new Date(),
      };
    }
  }

  private tcpCheck(
    entry: TargetRegistryEntry,
    hostPort: number,
    startTime: number
  ): Promise<HealthCheckResult> {
    return new Promise((resolve) => {
      const timeout = entry.healthCheck.timeoutMs;

      const socket = new net.Socket();
      let resolved = false;

      const done = (healthy: boolean, error?: string) => {
        if (resolved) return;
        resolved = true;
        socket.destroy();
        resolve({
          labId: entry.labId,
          healthy,
          responseTimeMs: Date.now() - startTime,
          error,
          checkedAt: new Date(),
        });
      };

      socket.setTimeout(timeout);
      socket.connect(hostPort, 'localhost', () => done(true));
      socket.on('error', (err) => done(false, err.message));
      socket.on('timeout', () => done(false, 'TCP connection timed out'));
    });
  }

  /**
   * Check all active sessions and return results.
   */
  async checkAll(
    sessions: Map<string, { containerId: string; hostPort: number; labId: string }>,
    targetMap: Map<string, TargetRegistryEntry>
  ): Promise<HealthCheckResult[]> {
    const results: HealthCheckResult[] = [];

    for (const [sessionId, session] of sessions.entries()) {
      const entry = targetMap.get(session.labId);
      if (!entry) continue;

      const result = await this.checkTarget(entry, session.hostPort);
      console.log(
        `[HealthChecker] ${session.labId} session=${sessionId} healthy=${result.healthy} ` +
        `${result.responseTimeMs !== undefined ? `(${result.responseTimeMs}ms)` : ''}`
      );
      results.push(result);
    }

    return results;
  }
}

// Singleton
let _instance: HealthChecker | null = null;

export function getHealthChecker(): HealthChecker {
  if (!_instance) {
    _instance = new HealthChecker();
  }
  return _instance;
}
