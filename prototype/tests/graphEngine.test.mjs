import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  buildGraphIndex,
  explainNode,
  computeBlastRadius,
  getEpistemicRadar,
  searchNodes,
} from "../src/graphEngine.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, "../..");

test("UI source code contains ZERO hardcoded POCOMA domain identifiers", () => {
  for (const rel of ["prototype/src/graphEngine.js", "prototype/src/app.js"]) {
    const content = fs.readFileSync(path.join(rootDir, rel), "utf8");
    for (const forbidden of ["pocoma", "PotBalance", "Shareholder", "Keycloak", "NatsWakeup", "GRT-exact-rational"]) {
      assert.equal(
        content.toLowerCase().includes(forbidden.toLowerCase()),
        false,
        `${rel} must not hardcode domain term '${forbidden}'`
      );
    }
  }
});

test("Graph engine works identically on non-POCOMA ClinicalRx witness model", () => {
  const clinical = JSON.parse(fs.readFileSync(path.join(rootDir, "prototype/src/demoFixture.json"), "utf8"));
  const idx = buildGraphIndex(clinical);
  assert.equal(idx.nodesById.size, 8);
  const exp = explainNode(idx, "IMP-dosing-guard");
  assert.ok(exp.why.purposes.some((p) => p.node.id === "PUR-safe-dosing"));
  assert.ok(exp.properties.guarantees.some((g) => g.node.id === "GRT-no-24h-overdose"));
  assert.ok(exp.proofs.some((p) => p.node.id === "EVD-test-concurrent-rx"));
});

test("Graph engine powers POCOMA SRM v1.2 teleology, radar, scenarios, and differentiated blast radius", () => {
  const pocoma = JSON.parse(
    fs.readFileSync(path.join(rootDir, "analyses/pocoma/model/pocoma-solution-model.json"), "utf8")
  );
  const idx = buildGraphIndex(pocoma);
  assert.equal(idx.nodesById.size, 253);
  assert.equal(idx.scenarios.length, 4);

  // 1. Teleology from L6 causal anchor -> upward to L1 Purpose & L2 Responsibility + Proofs
  const expFraction = explainNode(idx, "IMP-CLS-fraction-amount-weight");
  assert.ok(expFraction.why.responsibilities.length >= 1, "Fraction must trace up to accounting responsibilities");
  assert.ok(expFraction.proofs.length >= 1, "Fraction must surface verifying tests");

  // 2. Differentiated Blast Radius: NATS wakeup (OPTIMIZATION_ONLY) vs SQL Fencing (CONSTITUTIVE)
  const blastNats = computeBlastRadius(idx, "DSN-nats-ephemeral-wakeup");
  assert.ok(
    blastNats.optimizationGuarantees.some((g) => g.node.id === "GRT-eventual-projection-freshness-and-slo"),
    "NATS wakeup should classify freshness impact as OPTIMIZATION_ONLY"
  );
  const blastFencing = computeBlastRadius(idx, "DSN-two-tier-lease-and-slot-fencing");
  assert.ok(
    blastFencing.constitutiveGuarantees.length >= 1,
    "SQL fencing must classify impacted guarantees as CONSTITUTIVE"
  );

  // 3. Epistemic Radar surfaces contradictions, unknowns, findings, and uncommitted overlay
  const radar = getEpistemicRadar(idx);
  assert.equal(radar.contradicted.length, 3);
  assert.equal(radar.unknowns.length, 3);
  assert.ok(radar.findings.length >= 10);
  assert.ok(radar.overlayNodes.length >= 1, "Must detect UNCOMMITTED_OVERLAY S1-00 provenance");

  // 4. Global search works
  const hits = searchNodes(idx, "remboursement");
  assert.ok(hits.length >= 1);
});
