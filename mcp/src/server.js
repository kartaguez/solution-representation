#!/usr/bin/env node
/**
 * solution-representation-mcp (V1)
 * Read-only Model Context Protocol server exposing SRM v1.2 Solution Representation graphs
 * (teleology, differentiated blast radius, guarantee contracts, epistemic radar, causal scenarios,
 * and Git anti-staleness) over stdio transport.
 */

import path from "node:path";
import { fileURLToPath } from "node:url";
import { McpServer, ResourceTemplate } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import { loadSrmRuntime } from "./srmCore.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_MODEL_PATH = path.resolve(
  __dirname,
  "../../analyses/pocoma/model/pocoma-solution-model.json"
);

function parseCliArgs(argv) {
  const opts = {
    modelPath: process.env.SRM_MODEL_PATH || DEFAULT_MODEL_PATH,
    repoRoot: process.env.SRM_REPO_ROOT || null,
  };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--model" && argv[i + 1]) {
      opts.modelPath = argv[++i];
    } else if (argv[i] === "--repo-root" && argv[i + 1]) {
      opts.repoRoot = argv[++i];
    }
  }
  return opts;
}

function jsonToolResponse(payload) {
  return {
    content: [
      {
        type: "text",
        text: JSON.stringify(payload, null, 2),
      },
    ],
  };
}

export function createSrmMcpServer({ modelPath, repoRoot = null }) {
  const runtime = loadSrmRuntime({ modelPath, repoRoot });
  const server = new McpServer({
    name: "solution-representation-mcp",
    version: "1.0.0",
  });

  // ── TOOLS (7 decision-oriented read-only tools) ──────────────────────────────

  server.tool(
    "srm_context_for_files",
    "Pre-edit safety briefing for one or more repository file paths: returns anchored SRM nodes, teleology, constitutive vs optimization guarantees at risk, active findings/contradictions, related causal scenarios, and Git staleness warning.",
    {
      paths: z
        .array(z.string().min(1))
        .min(1)
        .describe("Relative repository file paths or path substrings (e.g. ['ReadPot.java', 'NatsWakeupTransport.java'])."),
    },
    async ({ paths }) => jsonToolResponse(runtime.formatContextForFiles(paths))
  );

  server.tool(
    "srm_why_exists",
    "Explain why an SRM node (code unit, design mechanism, capability, representation, or guarantee) exists: returns upstream purposes, responsibilities with uncoveredResidual, properties supported/threatened, proofs with harness limits, and verified provenance.",
    {
      nodeId: z.string().min(1).describe("Stable SRM node ID (e.g. 'IMP-CLS-fraction-amount-weight', 'DSN-nats-ephemeral-wakeup')."),
    },
    async ({ nodeId }) => jsonToolResponse(runtime.formatWhyExists(nodeId))
  );

  server.tool(
    "srm_blast_radius",
    "Compute transitive change-impact blast radius if a node (code, mechanism, or assumption) is modified or fails, strictly separating CONSTITUTIVE_NECESSARY safety/integrity impact from ACCELERATING_OPTIMIZATION latency-only impact.",
    {
      nodeId: z.string().min(1).describe("Origin SRM node ID to evaluate impact from."),
    },
    async ({ nodeId }) => jsonToolResponse(runtime.formatBlastRadius(nodeId))
  );

  server.tool(
    "srm_guarantee_contract",
    "Inspect the full assurance contract of a Guarantee: violationCondition, satisfactionPosture, validityEnvelope (scope, preconditions, limits, residualDefeaters), mechanisms grouped by causalRole, and falsifiable Evidence with harness gaps.",
    {
      guaranteeId: z.string().min(1).describe("Guarantee node ID starting with 'GRT-'."),
    },
    async ({ guaranteeId }) => jsonToolResponse(runtime.formatGuaranteeContract(guaranteeId))
  );

  server.tool(
    "srm_epistemic_radar",
    "Surface active contradictions (CONTRADICTED), knowledge gaps (UNKNOWN), confrontation findings (EpistemicFinding), non-verified guarantees, implicit assumptions, and assertions grounded in an uncommitted Git overlay.",
    {
      minSeverity: z
        .enum(["CRITICAL", "HIGH", "MEDIUM", "LOW"])
        .optional()
        .describe("Minimum finding severity to return (default: LOW)."),
      category: z
        .enum(["ALL", "CONTRADICTED", "UNKNOWN", "FINDINGS", "NON_VERIFIED", "IMPLICIT_ASSUMPTIONS", "OVERLAY"])
        .optional()
        .describe("Optional category filter (default: ALL)."),
    },
    async ({ minSeverity, category }) =>
      jsonToolResponse(runtime.formatEpistemicRadar({ minSeverity, category }))
  );

  server.tool(
    "srm_trace_scenario",
    "List available multi-step CausalScenarios (if scenarioId omitted) or return the ordered steps, anomaly flags, representations crossed, and guarantees at stake for a specific scenario (e.g. async cross-projection races).",
    {
      scenarioId: z
        .string()
        .optional()
        .describe("Optional scenario ID starting with 'SCN-'. Omit to list all scenarios."),
    },
    async ({ scenarioId }) => jsonToolResponse(runtime.formatTraceScenario(scenarioId))
  );

  server.tool(
    "srm_check_diff_impact",
    "Evaluate epistemic drift and impacted guarantees/proofs for a list of changed file paths (or automatically from read-only `git status --porcelain` if changedPaths is omitted and --repo-root is configured).",
    {
      changedPaths: z
        .array(z.string().min(1))
        .optional()
        .describe("Optional list of modified file paths. If omitted, reads live git status from --repo-root."),
    },
    async ({ changedPaths }) => jsonToolResponse(runtime.formatDiffImpact(changedPaths))
  );

  server.tool(
    "srm_get_guidelines",
    "Return the explicit and implicit engineering conventions, architectural idioms ('l'esprit du code'), and ADR tradeoffs that any evolution of this solution must respect. Filterable by category or module/scope.",
    {
      category: z
        .enum([
          "ALL",
          "ARCHITECTURE_BOUNDARY",
          "DOMAIN_MATH_AND_TYPES",
          "PERSISTENCE_AND_TX",
          "CONCURRENCY_AND_ASYNC",
          "SECURITY_AND_PRIVACY",
          "RUNTIME_AND_CONFIG",
          "VERIFICATION_AND_TESTS",
        ])
        .optional()
        .describe("Optional convention category filter (default: ALL)."),
      scopeFilter: z
        .string()
        .optional()
        .describe("Optional module or topic substring filter (e.g. 'domain-pot', 'read', 'security')."),
    },
    async ({ category, scopeFilter }) =>
      jsonToolResponse(runtime.formatGuidelines({ category, scopeFilter }))
  );

  // ── RESOURCES (4 read-only URI endpoints) ────────────────────────────────────

  server.resource("model-summary", "srm://model/summary", async (uri) => ({
    contents: [
      {
        uri: uri.href,
        mimeType: "application/json",
        text: JSON.stringify(runtime.formatModelSummary(), null, 2),
      },
    ],
  }));

  server.resource("radar-active", "srm://radar/active", async (uri) => ({
    contents: [
      {
        uri: uri.href,
        mimeType: "application/json",
        text: JSON.stringify(runtime.formatEpistemicRadar(), null, 2),
      },
    ],
  }));

  server.resource(
    "node-detail",
    new ResourceTemplate("srm://node/{id}", { list: undefined }),
    async (uri, { id }) => ({
      contents: [
        {
          uri: uri.href,
          mimeType: "application/json",
          text: JSON.stringify(runtime.formatWhyExists(String(id)), null, 2),
        },
      ],
    })
  );

  server.resource(
    "scenario-detail",
    new ResourceTemplate("srm://scenario/{id}", { list: undefined }),
    async (uri, { id }) => ({
      contents: [
        {
          uri: uri.href,
          mimeType: "application/json",
          text: JSON.stringify(runtime.formatTraceScenario(String(id)), null, 2),
        },
      ],
    })
  );

  server.resource("guidelines-markdown", "srm://guidelines/markdown", async (uri) => ({
    contents: [
      {
        uri: uri.href,
        mimeType: "text/markdown",
        text: runtime.formatGuidelinesMarkdown(),
      },
    ],
  }));

  // ── PROMPTS (2 reusable agent workflows) ─────────────────────────────────────

  server.prompt(
    "pre-edit-safety-brief",
    "Guide an AI coding agent to query SRM teleology, blast radius, and causal scenarios before editing target files.",
    {
      target_files: z.string().describe("Comma-separated list of file paths the agent intends to edit."),
    },
    async ({ target_files }) => ({
      messages: [
        {
          role: "user",
          content: {
            type: "text",
            text:
              `Avant toute modification sur [${target_files}], exécute dans l'ordre :\n` +
              `1. Appelle \`srm_context_for_files\` avec ces chemins et vérifie \`epistemicEnvelope.staleWarning\`.\n` +
              `2. Pour chaque ancre causale trouvée, distingue strictement les garanties \`CONSTITUTIVE_NECESSARY\` (invariants à ne pas casser) des garanties \`ACCELERATING_OPTIMIZATION\`.\n` +
              `3. Consulte tout scénario causal (\`srm_trace_scenario\`) ou anomalie (\`activeFindingsAndWarnings\`) rattaché avant de proposer ton changement.\n` +
              `4. Ne présente jamais une garantie \`PARTIALLY_SUPPORTED\` ou \`UNASSESSED\` comme pleinement prouvée.`,
          },
        },
      ],
    })
  );

  server.prompt(
    "pr-epistemic-review",
    "Guide an AI reviewer to audit a Git diff against SRM guarantees, uncovered residuals, and active contradictions.",
    {
      changed_files: z.string().describe("Comma-separated list of changed file paths in the PR or working tree."),
    },
    async ({ changed_files }) => ({
      messages: [
        {
          role: "user",
          content: {
            type: "text",
            text:
              `Effectue une revue épistémique des fichiers modifiés [${changed_files}] :\n` +
              `1. Appelle \`srm_check_diff_impact\` sur ces chemins pour identifier les garanties constitutives impactées et les preuves à rejouer.\n` +
              `2. Appelle \`srm_epistemic_radar\` (category="CONTRADICTED" puis "FINDINGS") pour vérifier si le diff aggrave ou résout une contradiction documentaire ou un angle mort de test.\n` +
              `3. Signale explicitement tout écart entre les preuves exécutées et la \`validityEnvelope\` des garanties touchées.`,
          },
        },
      ],
    })
  );

  return { server, runtime };
}

// Entrypoint when executed directly as a stdio MCP server
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const opts = parseCliArgs(process.argv.slice(2));
  const { server } = createSrmMcpServer(opts);
  const transport = new StdioServerTransport();
  await server.connect(transport);
}
