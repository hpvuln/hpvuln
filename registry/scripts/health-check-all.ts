import { ALL_TARGETS } from '../src/catalogue';

function run() {
  const readyTargets = ALL_TARGETS.filter(t => t.targetStatus === 'READY');
  
  console.log('--- HPVuln Live Health Check Information ---');
  console.log('Note: Live health checks require the actual Docker containers to be running.');
  console.log('Run `docker compose up` before executing the live health check API.\n');

  console.log(`Total Targets: ${ALL_TARGETS.length}`);
  console.log(`READY Targets: ${readyTargets.length}\n`);

  if (readyTargets.length > 0) {
    const tableData = readyTargets.map(t => ({
      LabID: t.labId,
      Name: t.name,
      Domain: t.domain,
      Severity: t.severity,
      Image: t.targetImage,
      Port: t.targetPort
    }));
    console.table(tableData);
  } else {
    console.log('No READY targets found.');
  }

  process.exit(0);
}

run();
