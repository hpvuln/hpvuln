import 'dotenv/config';
import express from 'express';
import helmet from 'helmet';
import cors from 'cors';
import rateLimit from 'express-rate-limit';
import { getLabProvisioner } from './services/LabProvisioner';

import catalogueRouter from './routes/catalogue';
import labsRouter from './routes/labs';
import flagsRouter from './routes/flags';
import { hpStampMiddleware } from './middleware/hpStamp';

// ============================================================
// HPVuln — Registry Service Entry Point
// Isolated vulnerable target management API
// Completely separate from HP Labs
// ============================================================

const PORT = parseInt(process.env.PORT ?? '3100', 10);
const NODE_ENV = process.env.NODE_ENV ?? 'development';
const HPLABS_ORIGIN = process.env.HPLABS_ORIGIN ?? 'http://localhost:3000';

const app = express();

// ─── Security middleware ──────────────────────────────────────
app.use(helmet({
  contentSecurityPolicy: false, // API server, no HTML
}));

app.use(cors({
  origin: [HPLABS_ORIGIN, 'http://localhost:3000', 'http://localhost:3001'],
  methods: ['GET', 'POST', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization', 'X-Session-Token', 'X-HP-User-Id'],
  exposedHeaders: ['X-HP-Server-Stamp', 'Server'],
  credentials: false,
}));

// Rotating per-user, per-request, per-API anti-cheat stamp (`Server: nginx/1.2 (HP-...)`)
app.use(hpStampMiddleware(process.env.HP_SERVER_BANNER || 'nginx/1.2'));

// ─── Body parsing ─────────────────────────────────────────────
app.use(express.json({ limit: '1mb' }));

// ─── General rate limiting ────────────────────────────────────
const generalLimiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 200,
  message: { error: 'Too many requests. Please slow down.' },
  standardHeaders: true,
  legacyHeaders: false,
});

app.use(generalLimiter);

// ─── Health check (no rate limit) ────────────────────────────
app.get('/health', (_req, res) => {
  res.json({
    status: 'ok',
    service: 'hpvuln-registry',
    version: '1.0.0',
    environment: NODE_ENV,
    timestamp: new Date().toISOString(),
  });
});

// ─── API Routes ───────────────────────────────────────────────
app.use('/api/catalogue', catalogueRouter);
app.use('/api/labs', labsRouter);
app.use('/api/flags', flagsRouter);

// ─── 404 handler ─────────────────────────────────────────────
app.use((_req, res) => {
  res.status(404).json({ error: 'Endpoint not found' });
});

// ─── Global error handler ─────────────────────────────────────
app.use((err: Error, _req: express.Request, res: express.Response, _next: express.NextFunction) => {
  console.error('[Error]', err.message);
  res.status(500).json({ error: 'Internal server error' });
});

// ─── Start server ─────────────────────────────────────────────
app.listen(PORT, () => {
  console.log('');
  console.log('  ██╗  ██╗██████╗ ██╗   ██╗██╗   ██╗██╗     ███╗   ██╗');
  console.log('  ██║  ██║██╔══██╗██║   ██║██║   ██║██║     ████╗  ██║');
  console.log('  ███████║██████╔╝██║   ██║██║   ██║██║     ██╔██╗ ██║');
  console.log('  ██╔══██║██╔═══╝ ╚██╗ ██╔╝██║   ██║██║     ██║╚██╗██║');
  console.log('  ██║  ██║██║      ╚████╔╝ ╚██████╔╝███████╗██║ ╚████║');
  console.log('  ╚═╝  ╚═╝╚═╝      ╚═══╝   ╚═════╝ ╚══════╝╚═╝  ╚═══╝');
  console.log('');
  console.log(`  Registry Service — hpvuln.in`);
  console.log(`  Environment : ${NODE_ENV}`);
  console.log(`  Listening   : http://localhost:${PORT}`);
  console.log(`  HP Labs     : ${HPLABS_ORIGIN}`);
  console.log('');
  console.log('  Routes:');
  console.log(`    GET  /health`);
  console.log(`    GET  /api/catalogue`);
  console.log(`    GET  /api/catalogue/summary`);
  console.log(`    GET  /api/catalogue/:labId`);
  console.log(`    POST /api/labs/start`);
  console.log(`    GET  /api/labs/:sessionId/status`);
  console.log(`    POST /api/labs/:sessionId/stop`);
  console.log(`    POST /api/flags/:labId/validate`);
  console.log('');
});

// ─── Periodic cleanup ─────────────────────────────────────────
setInterval(async () => {
  await getLabProvisioner().cleanupExpiredSessions();
}, 5 * 60 * 1000); // every 5 minutes

export default app;
