import crypto from 'crypto';
import type { Request, Response, NextFunction } from 'express';

// Rotating per-user, per-request, per-API anti-cheat stamp matching hplabs-app/src/lib/hpvuln/hpTokenEngine.ts
// Format: HP-<NONCE6>-<TSHEX8>-<SIG12>
// Canonical HMAC input: userId|METHOD|normalizedPath|httpStatus|evidenceTag|NONCE6|TSHEX8

function readCookie(req: Request, name: string): string {
  const raw = req.headers?.cookie;
  if (!raw) return '';
  const pairs = raw.split(';');
  for (const pair of pairs) {
    const idx = pair.indexOf('=');
    if (idx === -1) continue;
    const k = pair.slice(0, idx).trim();
    if (k !== name) continue;
    const v = pair.slice(idx + 1).trim();
    try {
      return decodeURIComponent(v);
    } catch {
      return v;
    }
  }
  return '';
}

function resolveUserId(req: Request): string {
  const sess = (req as unknown as { session?: Record<string, unknown> }).session;
  const candidates: unknown[] = [
    req.header('x-hp-user-id'),
    readCookie(req, 'hp_user_id'),
    sess?.user_id,
    sess?.userId,
    typeof req.query?.hunter === 'string' ? req.query.hunter : '',
  ];
  for (const c of candidates) {
    const s = String(c ?? '').trim();
    if (s) return s;
  }
  return 'anonymous';
}

export function normalizeStampPath(rawPath: string): string {
  const trimmed = (rawPath || '/').trim();
  const pathOnly = trimmed.split('?')[0].split('#')[0].replace(/\/+$/, '');
  return (pathOnly.startsWith('/') ? pathOnly : `/${pathOnly}`).toLowerCase() || '/';
}

export function mintHpRotatingStamp(params: {
  userId: string;
  method: string;
  endpointPath: string;
  httpStatus: number;
  evidenceTag?: string;
  nowSec?: number;
}): { token: string; serverHeader: string } | null {
  const secret = process.env.HPVULN_PROOF_SECRET?.trim();
  if (!secret) return null;

  const normPath = normalizeStampPath(params.endpointPath);
  const evidenceTag = (params.evidenceTag ?? 'nginx/1.2').trim();
  const userId = (params.userId ?? '').trim() || 'anonymous';
  const method = (params.method ?? 'GET').trim().toUpperCase();
  const nonce = crypto.randomBytes(3).toString('hex').toUpperCase();
  const tsSec = Math.floor(params.nowSec ?? Date.now() / 1000);
  const tsHex = tsSec.toString(16).toUpperCase().padStart(8, '0');

  const canonical = [
    userId,
    method,
    normPath,
    String(params.httpStatus),
    evidenceTag.toLowerCase(),
    nonce,
    tsHex,
  ].join('|');

  const sig = crypto
    .createHmac('sha256', secret)
    .update(canonical)
    .digest('hex')
    .slice(0, 12)
    .toUpperCase();

  const token = `HP-${nonce}-${tsHex}-${sig}`;
  const serverHeader = evidenceTag ? `${evidenceTag} (${token})` : token;
  return { token, serverHeader };
}

function mergeExposeHeaders(existing: unknown): string {
  const parts = String(existing ?? '')
    .split(',')
    .map((p) => p.trim())
    .filter(Boolean);
  const lower = new Set(parts.map((p) => p.toLowerCase()));
  if (!lower.has('x-hp-server-stamp')) parts.push('X-HP-Server-Stamp');
  if (!lower.has('server')) parts.push('Server');
  return parts.join(', ');
}

export function hpStampMiddleware(defaultEvidenceTag = 'nginx/1.2') {
  return (req: Request, res: Response, next: NextFunction) => {
    const evidenceTag = (process.env.HP_SERVER_BANNER ?? defaultEvidenceTag).trim() || 'nginx/1.2';
    const origWriteHead = res.writeHead;
    res.writeHead = function (this: Response, statusCode: number, ...rest: unknown[]) {
      const minted = mintHpRotatingStamp({
        userId: resolveUserId(req),
        method: req.method,
        endpointPath: req.originalUrl || req.path || '/',
        httpStatus: statusCode || res.statusCode || 200,
        evidenceTag,
      });
      if (minted && !res.headersSent) {
        res.setHeader('Server', minted.serverHeader);
        res.setHeader('X-HP-Server-Stamp', minted.token);
        res.setHeader('Access-Control-Expose-Headers', mergeExposeHeaders(res.getHeader('Access-Control-Expose-Headers')));
      }
      return (origWriteHead as (...args: unknown[]) => Response).apply(this, [statusCode, ...rest]);
    } as typeof res.writeHead;
    next();
  };
}
