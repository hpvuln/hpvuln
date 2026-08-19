/**
 * HPVuln Catalogue Validator
 * Run: npx ts-node scripts/validate-catalogue.ts
 *
 * Checks:
 * 1. No duplicate labIds
 * 2. All entries have a targetStatus
 * 3. READY entries have a non-empty targetImage
 * 4. READY entries have a valid targetPort
 * 5. Prints per-domain and per-status summary
 */

import { ALL_TARGETS } from '../src/catalogue';

const RED   = '\x1b[31m';
const GREEN = '\x1b[32m';
const CYAN  = '\x1b[36m';
const YELLOW = '\x1b[33m';
const BOLD  = '\x1b[1m';
const RESET = '\x1b[0m';

let errors = 0;

console.log(`\n${BOLD}${CYAN}╔══════════════════════════════════════════════╗`);
console.log(`║     HPVuln Catalogue Validator               ║`);
console.log(`╚══════════════════════════════════════════════╝${RESET}\n`);
console.log(`  Total entries: ${BOLD}${ALL_TARGETS.length}${RESET}\n`);

// ─── Check 1: No duplicate labIds ────────────────────────────
const seen = new Map<string, number>();
for (const t of ALL_TARGETS) {
  seen.set(t.labId, (seen.get(t.labId) ?? 0) + 1);
}
const duplicates = [...seen.entries()].filter(([, count]) => count > 1);
if (duplicates.length > 0) {
  console.log(`${RED}✗ DUPLICATE labIds found:${RESET}`);
  for (const [labId, count] of duplicates) {
    console.log(`    ${labId} appears ${count} times`);
    errors++;
  }
} else {
  console.log(`${GREEN}✓ No duplicate labIds${RESET}`);
}

// ─── Check 2: All entries have targetStatus ───────────────────
const noStatus = ALL_TARGETS.filter((t) => !t.targetStatus);
if (noStatus.length > 0) {
  console.log(`${RED}✗ Entries missing targetStatus:${RESET}`);
  noStatus.forEach((t) => { console.log(`    ${t.labId}`); errors++; });
} else {
  console.log(`${GREEN}✓ All entries have targetStatus${RESET}`);
}

// ─── Check 3: READY entries have targetImage ─────────────────
const readyNoImage = ALL_TARGETS.filter(
  (t) => t.targetStatus === 'READY' && !t.targetImage
);
if (readyNoImage.length > 0) {
  console.log(`${RED}✗ READY entries with empty targetImage:${RESET}`);
  readyNoImage.forEach((t) => { console.log(`    ${t.labId}`); errors++; });
} else {
  console.log(`${GREEN}✓ All READY entries have a targetImage${RESET}`);
}

// ─── Check 4: READY entries have a valid port ─────────────────
const readyBadPort = ALL_TARGETS.filter(
  (t) => t.targetStatus === 'READY' && (!t.targetPort || t.targetPort < 1 || t.targetPort > 65535)
);
if (readyBadPort.length > 0) {
  console.log(`${RED}✗ READY entries with invalid targetPort:${RESET}`);
  readyBadPort.forEach((t) => { console.log(`    ${t.labId} port=${t.targetPort}`); errors++; });
} else {
  console.log(`${GREEN}✓ All READY entries have valid ports${RESET}`);
}

// ─── Check 5: No COMING_SOON entries with targetImage ─────────
const comingSoonWithImage = ALL_TARGETS.filter(
  (t) => t.targetStatus === 'COMING_SOON' && t.targetImage !== ''
);
if (comingSoonWithImage.length > 0) {
  console.log(`${YELLOW}⚠ COMING_SOON entries with non-empty targetImage (review):${RESET}`);
  comingSoonWithImage.forEach((t) => console.log(`    ${t.labId}`));
} else {
  console.log(`${GREEN}✓ COMING_SOON entries correctly have no targetImage${RESET}`);
}

// ─── Summary Table ────────────────────────────────────────────
console.log(`\n${BOLD}${CYAN}Domain Summary:${RESET}`);
const domainMap: Record<string, number> = {};
for (const t of ALL_TARGETS) {
  domainMap[t.domain] = (domainMap[t.domain] ?? 0) + 1;
}
const domains = Object.entries(domainMap).sort();
for (const [domain, count] of domains) {
  console.log(`  ${domain.padEnd(20)} ${count} labs`);
}

console.log(`\n${BOLD}${CYAN}Status Summary:${RESET}`);
const statusMap: Record<string, number> = {};
for (const t of ALL_TARGETS) {
  statusMap[t.targetStatus] = (statusMap[t.targetStatus] ?? 0) + 1;
}
for (const [status, count] of Object.entries(statusMap)) {
  const color = status === 'READY' ? GREEN : status === 'COMING_SOON' ? YELLOW : RED;
  console.log(`  ${color}${status.padEnd(20)}${RESET} ${count} labs`);
}

console.log(`\n${BOLD}${CYAN}Severity Breakdown:${RESET}`);
const severityOrder = ['information', 'low', 'medium', 'high', 'critical'];
for (const sev of severityOrder) {
  const total  = ALL_TARGETS.filter((t) => t.severity === sev).length;
  const ready  = ALL_TARGETS.filter((t) => t.severity === sev && t.targetStatus === 'READY').length;
  const soon   = ALL_TARGETS.filter((t) => t.severity === sev && t.targetStatus === 'COMING_SOON').length;
  console.log(
    `  ${sev.padEnd(14)} total=${String(total).padStart(3)}  ` +
    `${GREEN}READY=${String(ready).padStart(3)}${RESET}  ` +
    `${YELLOW}COMING_SOON=${String(soon).padStart(3)}${RESET}`
  );
}

// ─── Final result ─────────────────────────────────────────────
console.log('');
if (errors > 0) {
  console.log(`${RED}${BOLD}✗ VALIDATION FAILED — ${errors} error(s) found.${RESET}\n`);
  process.exit(1);
} else {
  console.log(`${GREEN}${BOLD}✓ VALIDATION PASSED — catalogue is clean.${RESET}\n`);
  process.exit(0);
}
