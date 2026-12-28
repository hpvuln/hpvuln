import Docker from 'dockerode';
import crypto from 'crypto';
import { getFlagService } from './FlagService';
import type {
  TargetRegistryEntry,
  LabSession,
  ProvisionResult,
  SessionStatus,
} from '../types';

// ============================================================
// HPVuln — Lab Provisioner
// Docker SDK integration for isolated lab container lifecycle
// Each session gets its own container + isolated bridge network
// ============================================================

const SESSION_TTL_MINUTES = parseInt(process.env.LAB_SESSION_TTL_MINUTES ?? '120', 10);
const NETWORK_PREFIX = process.env.DOCKER_NETWORK_PREFIX ?? 'hpvuln_lab_';
const HOST_PORT_RANGE_START = 30000;
const HOST_PORT_RANGE_END = 39999;

interface ActiveSession {
  containerId: string;
  networkId: string;
  hostPort: number;
  labId: string;
  expiresAt: Date;
}

export class LabProvisioner {
  private docker: Docker;
  private activeSessions: Map<string, ActiveSession> = new Map();
  private usedPorts: Set<number> = new Set();

  constructor() {
    this.docker = new Docker({
      socketPath: process.env.DOCKER_SOCKET ?? '/var/run/docker.sock',
    });
  }

  /**
   * Provision an isolated Docker container for a lab session.
   * - Creates a private bridge network for the session
   * - Starts the target container with injected flag
   * - Returns reachable host:port for the student
   */
  async provision(
    entry: TargetRegistryEntry,
    session: LabSession
  ): Promise<ProvisionResult> {
    if (entry.targetStatus !== 'READY') {
      return {
        success: false,
        error: `Lab ${entry.labId} is not currently available. Status: ${entry.targetStatus}`,
      };
    }

    const networkName = `${NETWORK_PREFIX}${session.sessionId}`;
    let networkId: string | null = null;
    let containerId: string | null = null;

    try {
      // 1. Generate per-session flag
      const flagService = getFlagService();
      const flag = flagService.generateFlag(entry.labId, session.sessionId);

      // 2. Create isolated network
      const network = await this.docker.createNetwork({
        Name: networkName,
        Driver: 'bridge',
        Internal: !entry.isolationProfile.allowOutbound,
        Labels: {
          'hpvuln.session': session.sessionId,
          'hpvuln.lab': entry.labId,
          'hpvuln.managed': 'true',
        },
      });
      networkId = network.id;

      // 3. Find available host port
      const hostPort = this.allocatePort();

      // 4. Container environment
      const env = [
        `LAB_FLAG=${flag}`,
        `LAB_SESSION_ID=${session.sessionId}`,
        `LAB_ID=${entry.labId}`,
        `LAB_USER_ID=${session.userId}`,
      ];
      const proofSecret = process.env.HPVULN_PROOF_SECRET?.trim();
      if (proofSecret) {
        env.push(`HPVULN_PROOF_SECRET=${proofSecret}`);
        env.push(`HP_SERVER_BANNER=${(process.env.HP_SERVER_BANNER || 'nginx/1.2').trim()}`);
      }

      // 5. Start container
      const containerPort = `${entry.targetPort}/tcp`;
      const container = await this.docker.createContainer({
        Image: entry.targetImage,
        Env: env,
        ExposedPorts: { [containerPort]: {} },
        HostConfig: {
          PortBindings: {
            [containerPort]: [{ HostPort: String(hostPort) }],
          },
          NetworkMode: networkName,
          Memory: entry.isolationProfile.memoryLimitMb * 1024 * 1024,
          CpuShares: entry.isolationProfile.cpuShares,
          AutoRemove: false,
          CapDrop: ['ALL'],
          SecurityOpt: ['no-new-privileges:true'],
        },
        Labels: {
          'hpvuln.session': session.sessionId,
          'hpvuln.lab': entry.labId,
          'hpvuln.managed': 'true',
        },
      });
      containerId = container.id;
      await container.start();

      // 6. Track active session
      const expiresAt = new Date(Date.now() + SESSION_TTL_MINUTES * 60 * 1000);
      this.activeSessions.set(session.sessionId, {
        containerId,
        networkId,
        hostPort,
        labId: entry.labId,
        expiresAt,
      });

      console.log(
        `[LabProvisioner] Provisioned ${entry.labId} | session=${session.sessionId} | port=${hostPort}`
      );

      return {
        success: true,
        sessionId: session.sessionId,
        targetHost: 'localhost',
        targetPort: hostPort,
        expiresAt,
      };
    } catch (error) {
      // Clean up on failure
      if (containerId) {
        await this.docker
          .getContainer(containerId)
          .remove({ force: true })
          .catch(() => {});
      }
      if (networkId) {
        await this.docker
          .getNetwork(networkId)
          .remove()
          .catch(() => {});
      }

      const message = error instanceof Error ? error.message : String(error);
      console.error(`[LabProvisioner] Provision failed for ${entry.labId}: ${message}`);
      return { success: false, error: 'Failed to provision lab environment.' };
    }
  }

  /**
   * Stop and remove a lab session's container and network.
   */
  async deprovision(sessionId: string): Promise<void> {
    const active = this.activeSessions.get(sessionId);
    if (!active) {
      console.warn(`[LabProvisioner] No active session found: ${sessionId}`);
      return;
    }

    this.activeSessions.delete(sessionId);
    this.usedPorts.delete(active.hostPort);

    try {
      await this.docker
        .getContainer(active.containerId)
        .remove({ force: true });
    } catch {
      // Container may have already stopped
    }

    try {
      await this.docker.getNetwork(active.networkId).remove();
    } catch {
      // Network may have already been removed
    }

    console.log(`[LabProvisioner] Deprovisioned session ${sessionId}`);
  }

  /**
   * Get the status of a running container.
   */
  async getContainerStatus(
    sessionId: string
  ): Promise<'running' | 'stopped' | 'not_found'> {
    const active = this.activeSessions.get(sessionId);
    if (!active) return 'not_found';

    try {
      const info = await this.docker.getContainer(active.containerId).inspect();
      return info.State.Running ? 'running' : 'stopped';
    } catch {
      return 'not_found';
    }
  }

  getActiveSession(sessionId: string): ActiveSession | undefined {
    return this.activeSessions.get(sessionId);
  }

  getAllActiveSessions(): Map<string, ActiveSession> {
    return this.activeSessions;
  }

  /**
   * Allocate a random available port in the lab range.
   */
  private allocatePort(): number {
    let attempts = 0;
    while (attempts < 1000) {
      const port =
        HOST_PORT_RANGE_START +
        Math.floor(Math.random() * (HOST_PORT_RANGE_END - HOST_PORT_RANGE_START));
      if (!this.usedPorts.has(port)) {
        this.usedPorts.add(port);
        return port;
      }
      attempts++;
    }
    throw new Error('No available ports in the lab range. Too many active sessions.');
  }

  /**
   * Clean up expired sessions (call periodically).
   */
  async cleanupExpiredSessions(): Promise<void> {
    const now = new Date();
    for (const [sessionId, session] of this.activeSessions.entries()) {
      if (session.expiresAt < now) {
        console.log(`[LabProvisioner] Session ${sessionId} expired. Cleaning up.`);
        await this.deprovision(sessionId);
      }
    }
  }
}

// Singleton
let _instance: LabProvisioner | null = null;

export function getLabProvisioner(): LabProvisioner {
  if (!_instance) {
    _instance = new LabProvisioner();
  }
  return _instance;
}
