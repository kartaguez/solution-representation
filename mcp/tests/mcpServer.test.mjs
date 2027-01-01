import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const mcpDir = path.resolve(__dirname, "..");
const serverEntry = path.join(mcpDir, "src/server.js");
const pocomaModel = path.resolve(mcpDir, "../analyses/pocoma/model/pocoma-solution-model.json");
const clinicalModel = path.resolve(mcpDir, "../prototype/src/demoFixture.json");
const pocomaRepo = "/Users/julien.guezennec/Dev/projects/pocoma";

async function withMcpClient(args, fn) {
  const transport = new StdioClientTransport({
    command: process.execPath,
    args: [serverEntry, ...args],
  });
  const client = new Client({ name: "srm-mcp-test-client", version: "1.0.0" });
  await client.connect(transport);
  try {
    return await fn(client);
  } finally {
    await client.close();
  }
}

function parseToolJson(res) {
  assert.ok(Array.isArray(res.content) && res.content.length > 0);
  return JSON.parse(res.content[0].text);
}

test("MCP stdio server exposes all 7 tools, 4 resources, 2 prompts and EXACT_MATCH freshness on POCOMA", async () => {
  await withMcpClient(["--model", pocomaModel, "--repo-root", pocomaRepo], async (client) => {
    const toolsRes = await client.listTools();
    const toolNames = toolsRes.tools.map((t) => t.name).sort();
    assert.deepEqual(toolNames, [
      "srm_blast_radius",
      "srm_check_diff_impact",
      "srm_context_for_files",
      "srm_epistemic_radar",
      "srm_get_guidelines",
      "srm_guarantee_contract",
      "srm_trace_scenario",
      "srm_why_exists",
    ]);

    const promptsRes = await client.listPrompts();
    assert.deepEqual(
      promptsRes.prompts.map((p) => p.name).sort(),
      ["pr-epistemic-review", "pre-edit-safety-brief"]
    );

    const promptMsg = await client.getPrompt({
      name: "pre-edit-safety-brief",
      arguments: { target_files: "ReadPot.java" },
    });
    assert.ok(promptMsg.messages[0].content.text.includes("srm_context_for_files"));

    // Resources
    const summaryRes = await client.readResource({ uri: "srm://model/summary" });
    const summary = JSON.parse(summaryRes.contents[0].text);
    assert.equal(summary.epistemicEnvelope.freshnessStatus, "EXACT_MATCH");
    assert.equal(summary.counts.nodes, 253);
    assert.equal(summary.counts.scenarios, 4);

    const nodeRes = await client.readResource({ uri: "srm://node/IMP-CLS-fraction-amount-weight" });
    const nodeJson = JSON.parse(nodeRes.contents[0].text);
    assert.equal(nodeJson.node.id, "IMP-CLS-fraction-amount-weight");
    assert.ok(nodeJson.whyItExists.responsibilities.length >= 1);

    // Tool: srm_context_for_files on ReadPot.java
    const ctx = parseToolJson(
      await client.callTool({ name: "srm_context_for_files", arguments: { paths: ["ReadPot.java"] } })
    );
    assert.equal(ctx.epistemicEnvelope.freshnessStatus, "EXACT_MATCH");
    assert.equal(ctx.epistemicEnvelope.staleWarning, false);
    assert.ok(ctx.matchedNodeCount >= 1);
    assert.ok(
      ctx.preEditGuardrails.relatedScenarios.some((s) => s.id === "SCN-cross-projection-404-race") ||
        ctx.preEditGuardrails.activeFindingsAndWarnings.some(
          (f) => f.id === "FND-cross-projection-404-on-new-pot-or-newly-joined-member"
        )
    );
    // Closed-set guard surfacing on ReadController / supra-web-read!
    const ctxRoutes = parseToolJson(
      await client.callTool({
        name: "srm_context_for_files",
        arguments: { paths: ["app/supra-web-read/src/main/java/com/kartaguez/pocoma/supra/web/read/ReadController.java"] },
      })
    );
    assert.ok(
      ctxRoutes.preEditGuardrails.closedSetGuardsToUpdate.some(
        (g) => g.id === "EVD-GUARD-http-route-and-campaign-registries"
      ),
      "srm_context_for_files on ReadController must surface MonolithHttpCompositionPostgresTest & HttpCompositionPostgresTest"
    );

    // Tool: srm_blast_radius comparing NATS (optimization) vs SQL Fencing (constitutive)
    const blastNats = parseToolJson(
      await client.callTool({ name: "srm_blast_radius", arguments: { nodeId: "DSN-nats-ephemeral-wakeup" } })
    );
    assert.ok(
      blastNats.optimizationGuarantees.some((g) => g.id === "GRT-eventual-projection-freshness-and-slo")
    );

    const blastFencing = parseToolJson(
      await client.callTool({
        name: "srm_blast_radius",
        arguments: { nodeId: "DSN-two-tier-lease-and-slot-fencing" },
      })
    );
    assert.ok(blastFencing.constitutiveGuarantees.length >= 1);

    // Tool: srm_guarantee_contract
    const gContract = parseToolJson(
      await client.callTool({
        name: "srm_guarantee_contract",
        arguments: { guaranteeId: "GRT-exact-rational-zero-sum-balance" },
      })
    );
    assert.equal(gContract.guarantee.satisfactionPosture, "VERIFIED_IN_SCOPE");
    assert.ok(gContract.proofs.length >= 1);
    assert.ok(gContract.guarantee.validityEnvelope.residualDefeaters.length >= 1);

    // Tool: srm_epistemic_radar
    const radarContra = parseToolJson(
      await client.callTool({
        name: "srm_epistemic_radar",
        arguments: { category: "CONTRADICTED" },
      })
    );
    assert.equal(radarContra.contradicted.length, 3);

    // Tool: srm_trace_scenario
    const scn = parseToolJson(
      await client.callTool({
        name: "srm_trace_scenario",
        arguments: { scenarioId: "SCN-cross-projection-404-race" },
      })
    );
    assert.equal(scn.scenario.steps.length, 3);
    assert.equal(scn.scenario.steps[2].anomalyFlag, true);

    // Tool: srm_get_guidelines & Resource srm://guidelines/markdown
    const gdl = parseToolJson(
      await client.callTool({ name: "srm_get_guidelines", arguments: { scopeFilter: "domain-pot" } })
    );
    assert.ok(gdl.conventionCount >= 2);
    const gdlMd = await client.readResource({ uri: "srm://guidelines/markdown" });
    assert.ok(gdlMd.contents[0].text.includes("CNV-exact-rational-no-floats"));

    // Tool: srm_check_diff_impact (auto-reads POCOMA live S1-00 dirty working tree!)
    const diffImpact = parseToolJson(
      await client.callTool({ name: "srm_check_diff_impact", arguments: {} })
    );
    assert.ok(diffImpact.analyzedChangedPaths.length >= 20, "Should detect S1-00 uncommitted overlay paths");
    assert.ok(diffImpact.staleNodeCount >= 1);
  });
});

test("MCP anti-staleness detects live Git drift when a referenced file changes after model freeze", async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "srm-drift-test-"));
  try {
    execFileSync("git", ["init"], { cwd: tmpDir, stdio: "ignore" });
    execFileSync("git", ["config", "user.email", "test@example.com"], { cwd: tmpDir });
    execFileSync("git", ["config", "user.name", "Test"], { cwd: tmpDir });
    fs.writeFileSync(path.join(tmpDir, "dosing.py"), "v1\n");
    fs.writeFileSync(path.join(tmpDir, "clinical-spec.md"), "spec\n");
    execFileSync("git", ["add", "."], { cwd: tmpDir });
    execFileSync("git", ["commit", "-m", "init"], { cwd: tmpDir, stdio: "ignore" });
    const rev = execFileSync("git", ["rev-parse", "HEAD"], { cwd: tmpDir, encoding: "utf8" }).trim();

    const fixture = JSON.parse(fs.readFileSync(clinicalModel, "utf8"));
    fixture.metadata.subjectRepository.gitRevision = rev;
    fixture.metadata.subjectRepository.integritySha256 = "0000000000000000000000000000000000000000000000000000000000000000";
    const tmpModelPath = path.join(tmpDir, "clinical-model.json");
    fs.writeFileSync(tmpModelPath, JSON.stringify(fixture));

    // Modify dosing.py to simulate real code drift!
    fs.writeFileSync(path.join(tmpDir, "dosing.py"), "v2_modified\n");

    await withMcpClient(["--model", tmpModelPath, "--repo-root", tmpDir], async (client) => {
      const ctx = parseToolJson(
        await client.callTool({ name: "srm_context_for_files", arguments: { paths: ["dosing.py"] } })
      );
      assert.equal(ctx.epistemicEnvelope.freshnessStatus, "HEAD_MATCH_DIRTY_DRIFT");
      assert.equal(ctx.epistemicEnvelope.staleWarning, true);
      assert.ok(ctx.epistemicEnvelope.staleMatchedPaths.includes("dosing.py"));
    });
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test("MCP server works identically on non-POCOMA ClinicalRx witness model", async () => {
  await withMcpClient(["--model", clinicalModel], async (client) => {
    const summary = JSON.parse(
      (await client.readResource({ uri: "srm://model/summary" })).contents[0].text
    );
    assert.equal(summary.metadata.modelId, "clinical-rx-demo-v1-2");
    assert.equal(summary.epistemicEnvelope.freshnessStatus, "UNVERIFIED_NO_REPO");
    assert.equal(summary.counts.nodes, 8);
  });
});
