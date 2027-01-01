#!/usr/bin/env node
/**
 * Quantitative MCP benchmark measuring latency, payload size (bytes & est. tokens),
 * and surfaced critical facts/defeaters across 3 realistic POCOMA engineering tasks.
 */

import path from "node:path";
import { fileURLToPath } from "node:url";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const mcpDir = path.resolve(__dirname, "..");
const serverEntry = path.join(mcpDir, "src/server.js");
const pocomaModel = path.resolve(mcpDir, "../analyses/pocoma/model/pocoma-solution-model.json");
const pocomaRepo = "/Users/julien.guezennec/Dev/projects/pocoma";

async function measureCalls(client, calls) {
  const t0 = performance.now();
  let totalBytes = 0;
  const outputs = [];
  for (const c of calls) {
    const res = await client.callTool(c);
    const text = res.content[0].text;
    totalBytes += Buffer.byteLength(text, "utf8");
    outputs.push({ call: c.name, bytes: Buffer.byteLength(text, "utf8"), data: JSON.parse(text) });
  }
  const elapsedMs = Math.round(performance.now() - t0);
  return {
    toolCalls: calls.length,
    totalBytes,
    estTokens: Math.round(totalBytes / 4),
    elapsedMs,
    outputs,
  };
}

const transport = new StdioClientTransport({
  command: process.execPath,
  args: [serverEntry, "--model", pocomaModel, "--repo-root", pocomaRepo],
});
const client = new Client({ name: "srm-ab-benchmark", version: "1.0.0" });
await client.connect(transport);

try {
  // Task A: Asymmetric Impact Analysis (NATS vs ReadPot vs SQL Fencing)
  const taskA = await measureCalls(client, [
    { name: "srm_blast_radius", arguments: { nodeId: "DSN-nats-ephemeral-wakeup" } },
    { name: "srm_blast_radius", arguments: { nodeId: "DSN-two-tier-lease-and-slot-fencing" } },
    { name: "srm_context_for_files", arguments: { paths: ["ReadPot.java"] } },
  ]);

  // Task B: Feature & Fix Framing (Reimbursement proposals + 404/503 minVersion)
  const taskB = await measureCalls(client, [
    { name: "srm_why_exists", arguments: { nodeId: "RSP-propose-reimbursement-settlements" } },
    { name: "srm_guarantee_contract", arguments: { guaranteeId: "GRT-exact-rational-zero-sum-balance" } },
    { name: "srm_trace_scenario", arguments: { scenarioId: "SCN-cross-projection-404-race" } },
  ]);

  // Task C: Pre-Merge Risk Audit of S1-00 uncommitted overlay & test blind spots
  const taskC = await measureCalls(client, [
    { name: "srm_check_diff_impact", arguments: {} },
    { name: "srm_epistemic_radar", arguments: { minSeverity: "HIGH", category: "ALL" } },
  ]);

  console.log(
    JSON.stringify(
      {
        taskA: {
          toolCalls: taskA.toolCalls,
          totalBytes: taskA.totalBytes,
          estTokens: taskA.estTokens,
          elapsedMs: taskA.elapsedMs,
          natsOptimizationGuarantees: taskA.outputs[0].data.optimizationGuarantees.map((g) => g.id),
          fencingConstitutiveGuarantees: taskA.outputs[1].data.constitutiveGuarantees.map((g) => g.id),
          readPotFindings: taskA.outputs[2].data.preEditGuardrails.activeFindingsAndWarnings.map((f) => f.id),
        },
        taskB: {
          toolCalls: taskB.toolCalls,
          totalBytes: taskB.totalBytes,
          estTokens: taskB.estTokens,
          elapsedMs: taskB.elapsedMs,
          reimbursementPosture: taskB.outputs[0].data.node.satisfactionPosture,
          rationalDefeaters: taskB.outputs[1].data.guarantee.validityEnvelope?.residualDefeaters,
          scenarioAnomalySteps: taskB.outputs[2].data.scenario.steps.filter((s) => s.anomalyFlag).length,
        },
        taskC: {
          toolCalls: taskC.toolCalls,
          totalBytes: taskC.totalBytes,
          estTokens: taskC.estTokens,
          elapsedMs: taskC.elapsedMs,
          detectedDirtyPaths: taskC.outputs[0].data.analyzedChangedPaths.length,
          staleMatchedNodes: taskC.outputs[0].data.staleNodeCount,
          contradictions: taskC.outputs[1].data.contradicted.length,
          highFindings: taskC.outputs[1].data.findings.length,
          unknowns: taskC.outputs[1].data.unknowns.length,
        },
      },
      null,
      2
    )
  );
} finally {
  await client.close();
}
