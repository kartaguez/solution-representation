/**
 * Shared SRM v1.2 query, reasoning-view formatting, file-grounding, and Git anti-staleness core
 * for solution-representation-mcp. Reuses prototype/src/graphEngine.js directly so human and AI
 * views share one single source of analytical truth.
 */

import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { execFileSync } from "node:child_process";
import {
  buildGraphIndex,
  explainNode,
  computeBlastRadius,
  getEpistemicRadar,
  searchNodes,
} from "../../prototype/src/graphEngine.js";

const SEVERITY_RANK = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3 };

function compactNode(n) {
  if (!n) return null;
  const out = {
    id: n.id,
    stratum: n.stratum,
    kind: n.kind,
    title: n.title,
    epistemicStatus: n.epistemicStatus,
  };
  if (n.satisfactionPosture) out.satisfactionPosture = n.satisfactionPosture;
  if (n.attributes?.anchorRole) out.anchorRole = n.attributes.anchorRole;
  if (n.attributes?.severity) out.severity = n.attributes.severity;
  if (n.attributes?.findingType) out.findingType = n.attributes.findingType;
  if (n.attributes?.modality) out.modality = n.attributes.modality;
  return out;
}

function runGit(repoRoot, args) {
  return execFileSync("git", ["-C", repoRoot, ...args], {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  });
}

/**
 * Read-only Git freshness & drift check comparing the loaded SRM model's frozen SHA/fingerprint
 * against the live target repository (if provided). Never modifies the target repository.
 */
export function computeFreshnessEnvelope(model, repoRoot) {
  const subj = model.metadata?.subjectRepository || {};
  const modelRev = subj.gitRevision || null;
  const modelHash = subj.integritySha256 || null;

  if (!repoRoot || !fs.existsSync(repoRoot)) {
    return {
      freshnessStatus: "UNVERIFIED_NO_REPO",
      modelGitRevision: modelRev,
      currentGitRevision: null,
      driftedPaths: [],
      note: "Aucun --repo-root Git accessible : fraîcheur non vérifiée en direct.",
    };
  }

  try {
    const head = runGit(repoRoot, ["rev-parse", "HEAD"]).trim();
    const status = runGit(repoRoot, ["status", "--porcelain"]);
    const diff = runGit(repoRoot, ["diff", "HEAD"]);
    const liveHash = crypto
      .createHash("sha256")
      .update(`${head}\n${status}${diff}`, "utf8")
      .digest("hex");

    const dirtyPaths = status
      .split(/\r?\n/)
      .filter((l) => l.length >= 4)
      .map((l) => l.slice(3).trim());

    if (modelRev && head === modelRev) {
      if (modelHash && liveHash === modelHash) {
        return {
          freshnessStatus: "EXACT_MATCH",
          modelGitRevision: modelRev,
          currentGitRevision: head,
          driftedPaths: [],
          dirtyOverlayPaths: dirtyPaths,
          note: "Empreinte SHA-256 (HEAD + status + diff) strictement identique au modèle SRM compilé.",
        };
      }
      return {
        freshnessStatus: "HEAD_MATCH_DIRTY_DRIFT",
        modelGitRevision: modelRev,
        currentGitRevision: head,
        driftedPaths: dirtyPaths,
        note: "Même HEAD Git, mais l'arbre de travail diffère de l'empreinte gelée du modèle : les assertions portant sur driftedPaths peuvent être STALE.",
      };
    }

    let committedDiffPaths = [];
    if (modelRev) {
      try {
        committedDiffPaths = runGit(repoRoot, ["diff", "--name-only", `${modelRev}..HEAD`])
          .split(/\r?\n/)
          .map((s) => s.trim())
          .filter(Boolean);
      } catch {
        committedDiffPaths = [];
      }
    }
    const drifted = Array.from(new Set([...committedDiffPaths, ...dirtyPaths]));
    return {
      freshnessStatus: "HEAD_DIVERGED",
      modelGitRevision: modelRev,
      currentGitRevision: head,
      driftedPaths: drifted,
      note: `Le dépôt a divergé de ${modelRev} vers ${head} (${drifted.length} fichier(s) modifiés/non commis).`,
    };
  } catch (err) {
    return {
      freshnessStatus: "UNVERIFIED_NO_REPO",
      modelGitRevision: modelRev,
      currentGitRevision: null,
      driftedPaths: [],
      note: `Impossible d'inspecter Git dans ${repoRoot}: ${err.message}`,
    };
  }
}

export function loadSrmRuntime({ modelPath, repoRoot = null }) {
  const absModelPath = path.resolve(modelPath);
  const model = JSON.parse(fs.readFileSync(absModelPath, "utf8"));
  const index = buildGraphIndex(model);

  // Reverse index: normalized provenance path -> Set(nodeId)
  const nodesByPath = new Map();
  for (const node of index.nodesById.values()) {
    for (const p of node.provenance || []) {
      if (!p.path) continue;
      const norm = p.path.replaceAll("\\", "/");
      if (!nodesByPath.has(norm)) nodesByPath.set(norm, new Set());
      nodesByPath.get(norm).add(node.id);
    }
  }

  function matchNodesForPath(queryPath) {
    const q = String(queryPath || "").replaceAll("\\", "/").replace(/^\.\//, "").trim();
    if (!q) return [];
    const matched = new Set();
    for (const [storedPath, idSet] of nodesByPath.entries()) {
      if (storedPath === q || storedPath.endsWith(q) || storedPath.includes(q) || q.endsWith(storedPath)) {
        for (const id of idSet) matched.add(id);
      }
    }
    // Also check if a node ID or module name matches the path segment (e.g. app/engine-read-pot/...)
    const modMatch = q.match(/^app\/([^/]+)\//);
    if (modMatch) {
      const modNodeId = `IMP-MOD-${modMatch[1]}`;
      if (index.nodesById.has(modNodeId)) matched.add(modNodeId);
    }
    return Array.from(matched).map((id) => index.nodesById.get(id)).filter(Boolean);
  }

  function getEnvelope(touchedPaths = []) {
    const env = computeFreshnessEnvelope(model, repoRoot);
    const driftedSet = new Set(env.driftedPaths || []);
    const staleMatched = touchedPaths.filter((tp) => {
      const norm = String(tp).replaceAll("\\", "/").replace(/^\.\//, "");
      return Array.from(driftedSet).some((d) => d === norm || d.endsWith(norm) || norm.endsWith(d));
    });
    return {
      schemaVersion: model.schemaVersion,
      modelId: model.metadata?.modelId,
      ...env,
      staleWarning: staleMatched.length > 0,
      staleMatchedPaths: staleMatched,
    };
  }

  function formatModelSummary() {
    const strataCounts = {};
    const epistemicCounts = {};
    for (const n of index.nodesById.values()) {
      strataCounts[n.stratum] = (strataCounts[n.stratum] || 0) + 1;
      epistemicCounts[n.epistemicStatus] = (epistemicCounts[n.epistemicStatus] || 0) + 1;
    }
    const radar = getEpistemicRadar(index);
    return {
      epistemicEnvelope: getEnvelope(),
      metadata: model.metadata,
      counts: {
        nodes: index.nodesById.size,
        relations: (model.relations || []).length,
        scenarios: index.scenarios.length,
        contradictions: radar.contradicted.length,
        unknowns: radar.unknowns.length,
        findings: radar.findings.length,
      },
      strataCounts,
      epistemicCounts,
      scenarios: index.scenarios.map((s) => ({
        id: s.id,
        scenarioKind: s.scenarioKind,
        title: s.title,
      })),
    };
  }

  function formatWhyExists(nodeId) {
    const exp = explainNode(index, nodeId);
    if (!exp) {
      return {
        error: `Node '${nodeId}' not found.`,
        suggestions: searchNodes(index, nodeId).slice(0, 5).map(compactNode),
      };
    }
    const n = exp.node;
    const provPaths = (n.provenance || []).map((p) => p.path).filter(Boolean);
    return {
      epistemicEnvelope: getEnvelope(provPaths),
      node: {
        ...compactNode(n),
        description: n.description,
        attributes: n.attributes || {},
        validityEnvelope: n.validityEnvelope || null,
        provenance: n.provenance || [],
      },
      whyItExists: {
        world: exp.why.world.map((x) => compactNode(x.node)),
        purposes: exp.why.purposes.map((x) => compactNode(x.node)),
        responsibilities: exp.why.responsibilities.map((x) => ({
          ...compactNode(x.node),
          uncoveredResidual: x.node.attributes?.uncoveredResidual || [],
        })),
        representations: exp.why.representations.map((x) => ({
          ...compactNode(x.node),
          representationStage: x.node.attributes?.representationStage,
          authorityPolicy: x.node.attributes?.authorityPolicy,
        })),
      },
      propertiesSupportedOrThreatened: {
        guarantees: exp.properties.guarantees.map((g) => ({
          ...compactNode(g.node),
          viaPredicate: g.predicate,
          causalRole: g.causalRole,
          violationCondition: g.node.attributes?.violationCondition || null,
        })),
        threats: exp.properties.threats.map((t) => ({ ...compactNode(t.node), viaPredicate: t.predicate })),
        assumptions: exp.properties.assumptions.map((a) => ({
          ...compactNode(a.node),
          explicitness: a.node.attributes?.explicitness,
        })),
      },
      proofsAndAnomalies: {
        proofs: exp.proofs.map((p) => ({
          ...compactNode(p.node),
          viaPredicate: p.predicate,
          evidenceKind: p.node.attributes?.evidenceKind,
          falsifiedProperty: p.node.attributes?.falsifiedProperty,
          harnessAssumptions: p.node.attributes?.harnessAssumptions || [],
          residualGapVsEnvelope: p.node.attributes?.residualGapVsEnvelope || null,
        })),
        findings: exp.findings.map((f) => ({
          ...compactNode(f.node),
          description: f.node.description,
        })),
      },
    };
  }

  function formatBlastRadius(nodeId) {
    const res = computeBlastRadius(index, nodeId);
    if (!res) {
      return {
        error: `Node '${nodeId}' not found.`,
        suggestions: searchNodes(index, nodeId).slice(0, 5).map(compactNode),
      };
    }
    const provPaths = (res.origin.provenance || []).map((p) => p.path).filter(Boolean);
    return {
      epistemicEnvelope: getEnvelope(provPaths),
      origin: compactNode(res.origin),
      summary: {
        constitutiveGuaranteesAtRisk: res.constitutiveGuarantees.length,
        optimizationOnlyGuarantees: res.optimizationGuarantees.length,
        impactedResponsibilities: res.responsibilities.length,
        impactedRepresentations: res.representations.length,
      },
      constitutiveGuarantees: res.constitutiveGuarantees.map((x) => ({
        ...compactNode(x.node),
        depth: x.depth,
        viaPredicate: x.viaPredicate,
        violationCondition: x.node.attributes?.violationCondition || null,
      })),
      optimizationGuarantees: res.optimizationGuarantees.map((x) => ({
        ...compactNode(x.node),
        depth: x.depth,
        viaPredicate: x.viaPredicate,
      })),
      impactedResponsibilities: res.responsibilities.map((x) => ({
        ...compactNode(x.node),
        uncoveredResidual: x.node.attributes?.uncoveredResidual || [],
      })),
      impactedRepresentations: res.representations.map((x) => compactNode(x.node)),
      impactedCapabilities: res.capabilities.map((x) => compactNode(x.node)),
    };
  }

  function formatGuaranteeContract(guaranteeId) {
    const g = index.nodesById.get(guaranteeId);
    if (!g || g.kind !== "Guarantee") {
      const allG = (index.byStratum.get("L3_GUARANTEE") || []).map(compactNode);
      return { error: `Guarantee '${guaranteeId}' not found.`, availableGuarantees: allG };
    }
    const incoming = index.incoming.get(guaranteeId) || [];
    const mechanisms = [];
    const proofs = [];
    const assumptions = [];
    const threats = [];
    const findings = [];
    const responsibilities = [];

    for (const r of incoming) {
      const s = index.nodesById.get(r.source);
      if (!s) continue;
      if (["guarantees", "contributesTo"].includes(r.predicate) && ["Capability", "DesignConstruct", "ImplementationUnit"].includes(s.kind)) {
        mechanisms.push({ ...compactNode(s), predicate: r.predicate, causalRole: r.causalRole || null, rationale: r.rationale || null });
      } else if (s.kind === "Evidence") {
        proofs.push({
          ...compactNode(s),
          predicate: r.predicate,
          evidenceKind: s.attributes?.evidenceKind,
          falsifiedProperty: s.attributes?.falsifiedProperty,
          testedMechanismIds: s.attributes?.testedMechanismIds || [],
          harnessAssumptions: s.attributes?.harnessAssumptions || [],
          residualGapVsEnvelope: s.attributes?.residualGapVsEnvelope || null,
        });
      } else if (s.kind === "Assumption") {
        assumptions.push({ ...compactNode(s), explicitness: s.attributes?.explicitness, description: s.description });
      } else if (s.kind === "ThreatOrFailureMode") {
        threats.push({ ...compactNode(s), description: s.description });
      } else if (s.kind === "EpistemicFinding") {
        findings.push({ ...compactNode(s), description: s.description });
      } else if (s.kind === "Responsibility") {
        responsibilities.push(compactNode(s));
      }
    }

    return {
      epistemicEnvelope: getEnvelope((g.provenance || []).map((p) => p.path).filter(Boolean)),
      guarantee: {
        ...compactNode(g),
        description: g.description,
        guaranteeCategory: g.attributes?.guaranteeCategory,
        guaranteeOrigin: g.attributes?.guaranteeOrigin,
        violationCondition: g.attributes?.violationCondition,
        subjectIds: g.attributes?.subjectIds || [],
        validityEnvelope: g.validityEnvelope || null,
        provenance: g.provenance || [],
      },
      requiredByResponsibilities: responsibilities,
      mechanismsByCausalRole: {
        constitutiveNecessary: mechanisms.filter((m) => m.causalRole === "CONSTITUTIVE_NECESSARY"),
        acceleratingOptimization: mechanisms.filter((m) => m.causalRole === "ACCELERATING_OPTIMIZATION"),
        defensiveRedundant: mechanisms.filter((m) => m.causalRole === "DEFENSIVE_REDUNDANT"),
        unspecifiedRole: mechanisms.filter((m) => !m.causalRole),
      },
      proofs,
      assumptions,
      threats,
      findings,
    };
  }

  function formatEpistemicRadar({ minSeverity = "LOW", category = "ALL" } = {}) {
    const radar = getEpistemicRadar(index);
    const maxRank = SEVERITY_RANK[minSeverity] ?? 3;
    const filterFindings = radar.findings.filter(
      (f) => (SEVERITY_RANK[f.attributes?.severity || "LOW"] ?? 3) <= maxRank
    );

    const payload = { epistemicEnvelope: getEnvelope() };
    const want = (c) => category === "ALL" || category === c;
    if (want("CONTRADICTED")) payload.contradicted = radar.contradicted.map((n) => ({ ...compactNode(n), description: n.description }));
    if (want("UNKNOWN")) payload.unknowns = radar.unknowns.map((n) => ({ ...compactNode(n), description: n.description }));
    if (want("FINDINGS")) payload.findings = filterFindings.map((n) => ({ ...compactNode(n), description: n.description }));
    if (want("NON_VERIFIED")) {
      payload.nonVerifiedGuarantees = radar.nonVerifiedGuarantees.map((n) => ({
        ...compactNode(n),
        violationCondition: n.attributes?.violationCondition || null,
        residualDefeaters: n.validityEnvelope?.residualDefeaters || [],
      }));
    }
    if (want("IMPLICIT_ASSUMPTIONS")) {
      payload.implicitAssumptions = radar.implicitAssumptions.map((n) => ({ ...compactNode(n), description: n.description }));
    }
    if (want("OVERLAY")) {
      payload.uncommittedOverlayNodes = radar.overlayNodes.map(compactNode);
    }
    return payload;
  }

  function formatTraceScenario(scenarioId) {
    if (!scenarioId) {
      return {
        epistemicEnvelope: getEnvelope(),
        scenarios: index.scenarios.map((s) => ({
          id: s.id,
          scenarioKind: s.scenarioKind,
          title: s.title,
          description: s.description,
          stepCount: s.steps.length,
          anomalySteps: s.steps.filter((st) => st.anomalyFlag).length,
        })),
      };
    }
    const scn = index.scenarios.find((s) => s.id === scenarioId);
    if (!scn) {
      return {
        error: `Scenario '${scenarioId}' not found.`,
        availableScenarioIds: index.scenarios.map((s) => s.id),
      };
    }
    return {
      epistemicEnvelope: getEnvelope(),
      scenario: scn,
      involvedNodes: (scn.involvedNodeIds || []).map((id) => compactNode(index.nodesById.get(id))).filter(Boolean),
    };
  }

  function formatContextForFiles(paths) {
    const matchedNodesMap = new Map();
    const perFileMatches = {};
    for (const p of paths) {
      const hits = matchNodesForPath(p);
      perFileMatches[p] = hits.map(compactNode);
      for (const n of hits) matchedNodesMap.set(n.id, n);
    }

    const constitutiveGuarantees = new Map();
    const optimizationGuarantees = new Map();
    const responsibilities = new Map();
    const findings = new Map();
    const proofs = new Map();
    const relatedScenarios = new Map();
    const closedSetGuards = new Map();

    for (const n of matchedNodesMap.values()) {
      const exp = explainNode(index, n.id);
      const blast = computeBlastRadius(index, n.id);
      if (exp) {
        for (const r of exp.why.responsibilities) responsibilities.set(r.node.id, r.node);
        for (const f of exp.findings) findings.set(f.node.id, f.node);
        for (const pr of exp.proofs) {
          proofs.set(pr.node.id, pr.node);
          if (pr.node.attributes?.closedSetGuard) closedSetGuards.set(pr.node.id, pr.node);
        }
      }
      if (blast) {
        for (const g of blast.constitutiveGuarantees) constitutiveGuarantees.set(g.node.id, g.node);
        for (const g of blast.optimizationGuarantees) optimizationGuarantees.set(g.node.id, g.node);
        for (const r of blast.responsibilities) responsibilities.set(r.node.id, r.node);
      }
      for (const scn of index.scenarios) {
        if ((scn.involvedNodeIds || []).includes(n.id)) relatedScenarios.set(scn.id, scn);
      }
    }

    // Also scan all closed-set Evidence nodes whose testedMechanismIds or provenance match any matched node or path
    for (const ev of index.byStratum.get("TRANSVERSE") || []) {
      if (ev.kind === "Evidence" && ev.attributes?.closedSetGuard) {
        const tested = ev.attributes.testedMechanismIds || [];
        if (tested.some((id) => matchedNodesMap.has(id))) {
          closedSetGuards.set(ev.id, ev);
        }
      }
    }

    return {
      epistemicEnvelope: getEnvelope(paths),
      queriedPaths: paths,
      matchedNodeCount: matchedNodesMap.size,
      perFileMatches,
      preEditGuardrails: {
        closedSetGuardsToUpdate: Array.from(closedSetGuards.values()).map((g) => ({
          ...compactNode(g),
          guardedRegistryKind: g.attributes?.guardedRegistryKind || null,
          description: g.description,
          testPaths: (g.provenance || []).map((p) => p.path).filter(Boolean),
        })),
        constitutiveGuaranteesAtRisk: Array.from(constitutiveGuarantees.values()).map((g) => ({
          ...compactNode(g),
          violationCondition: g.attributes?.violationCondition || null,
          residualDefeaters: g.validityEnvelope?.residualDefeaters || [],
        })),
        optimizationOnlyGuarantees: Array.from(optimizationGuarantees.values()).map(compactNode),
        responsibilitiesAndResiduals: Array.from(responsibilities.values()).map((r) => ({
          ...compactNode(r),
          uncoveredResidual: r.attributes?.uncoveredResidual || [],
        })),
        activeFindingsAndWarnings: Array.from(findings.values()).map((f) => ({
          ...compactNode(f),
          description: f.description,
        })),
        relatedScenarios: Array.from(relatedScenarios.values()).map((s) => ({
          id: s.id,
          scenarioKind: s.scenarioKind,
          title: s.title,
        })),
        relevantProofs: Array.from(proofs.values()).map((p) => ({
          ...compactNode(p),
          evidenceKind: p.attributes?.evidenceKind,
          residualGapVsEnvelope: p.attributes?.residualGapVsEnvelope || null,
        })),
      },
    };
  }

  function formatDiffImpact(changedPaths) {
    const env = getEnvelope(changedPaths || []);
    let effectivePaths = changedPaths && changedPaths.length > 0 ? changedPaths : null;
    if (!effectivePaths && repoRoot) {
      try {
        effectivePaths = runGit(repoRoot, ["status", "--porcelain"])
          .split(/\r?\n/)
          .filter((l) => l.length >= 4)
          .map((l) => l.slice(3).trim());
      } catch {
        effectivePaths = [];
      }
    }
    effectivePaths = effectivePaths || [];
    const ctx = formatContextForFiles(effectivePaths);
    return {
      epistemicEnvelope: env,
      analyzedChangedPaths: effectivePaths,
      staleNodeCount: ctx.matchedNodeCount,
      affectedNodes: Object.values(ctx.perFileMatches).flat().reduce((acc, item) => {
        if (!acc.some((x) => x.id === item.id)) acc.push(item);
        return acc;
      }, []),
      impactAssessment: ctx.preEditGuardrails,
    };
  }

  function formatGuidelines({ category = "ALL", scopeFilter = null } = {}) {
    let list = model.conventions || [];
    if (category && category !== "ALL") {
      list = list.filter((c) => c.category === category);
    }
    if (scopeFilter) {
      const q = scopeFilter.toLowerCase();
      list = list.filter(
        (c) =>
          (c.appliesToScopes || []).some((s) => s.toLowerCase().includes(q) || q.includes(s.toLowerCase().replace("*", ""))) ||
          c.title.toLowerCase().includes(q) ||
          c.rule.toLowerCase().includes(q)
      );
    }
    const decisions = (index.byStratum.get("L5_DESIGN") || [])
      .filter((n) => n.kind === "DesignDecision")
      .map((d) => ({ id: d.id, title: d.title, tradeoffs: d.attributes?.tradeoffs || null }));
    return {
      epistemicEnvelope: getEnvelope(),
      conventionCount: list.length,
      architecturalDecisions: decisions,
      conventions: list,
    };
  }

  function formatGuidelinesMarkdown() {
    const convs = model.conventions || [];
    const lines = [
      `# Evolution Guidelines — ${model.metadata?.solutionName || model.metadata?.modelId}`,
      "",
      `> SRM ${model.schemaVersion} | Git ${(model.metadata?.subjectRepository?.gitRevision || "").slice(0, 10)}`,
      "",
    ];
    for (const c of convs) {
      lines.push(`## ${c.id} — ${c.title} [${c.enforcementStatus}]`);
      lines.push(`- **Règle** : ${c.rule}`);
      lines.push(`- **Pourquoi** : ${c.rationale}`);
      if (c.doExamples?.length) lines.push(`- **À faire** : ${c.doExamples.join(" | ")}`);
      if (c.dontExamples?.length) lines.push(`- **À proscrire** : ${c.dontExamples.join(" | ")}`);
      lines.push("");
    }
    return lines.join("\n");
  }

  return {
    model,
    index,
    repoRoot,
    formatModelSummary,
    formatWhyExists,
    formatBlastRadius,
    formatGuaranteeContract,
    formatEpistemicRadar,
    formatTraceScenario,
    formatContextForFiles,
    formatDiffImpact,
    formatGuidelines,
    formatGuidelinesMarkdown,
  };
}
