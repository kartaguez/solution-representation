/**
 * Pure, UI-independent SRM v1.2 graph query, teleology, radar, and blast-radius engine.
 * Contains ZERO domain-specific or project-specific identifiers.
 */

const STRATUM_ORDER = [
  "L0_WORLD",
  "L1_PURPOSE",
  "L2_RESPONSIBILITY",
  "L3_GUARANTEE",
  "L4_CAPABILITY",
  "L5_DESIGN",
  "L6_IMPLEMENTATION",
  "TRANSVERSE",
];

const SEVERITY_RANK = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3 };

export function buildGraphIndex(model) {
  const nodesById = new Map();
  const outgoing = new Map();
  const incoming = new Map();
  const byStratum = new Map(STRATUM_ORDER.map((s) => [s, []]));

  for (const node of model.nodes || []) {
    nodesById.set(node.id, node);
    outgoing.set(node.id, []);
    incoming.set(node.id, []);
    if (!byStratum.has(node.stratum)) byStratum.set(node.stratum, []);
    byStratum.get(node.stratum).push(node);
  }

  for (const rel of model.relations || []) {
    if (!nodesById.has(rel.source) || !nodesById.has(rel.target)) continue;
    outgoing.get(rel.source).push(rel);
    incoming.get(rel.target).push(rel);
  }

  return {
    model,
    nodesById,
    outgoing,
    incoming,
    byStratum,
    scenarios: model.scenarios || [],
  };
}

/**
 * Compute teleological explanation ("Why it exists", "Properties it supports/threatens",
 * and "Supporting Proofs & Findings") for any node in an SRM model.
 */
export function explainNode(index, nodeId) {
  const node = index.nodesById.get(nodeId);
  if (!node) return null;

  // 1. Upstream "Why it exists": traverse toward L2_RESPONSIBILITY, L1_PURPOSE, L0_WORLD
  const upwardPredicates = new Set([
    "implements",
    "contributesTo",
    "guarantees",
    "mitigates",
    "assumesResponsibilityFor",
    "represents",
    "derivesFromAuthority",
  ]);
  const reverseUpwardPredicates = new Set(["requires", "stewards", "motivates", "decomposesInto"]);

  const visitedUp = new Set([nodeId]);
  const queueUp = [{ id: nodeId, depth: 0, path: [nodeId] }];
  const reachedPurposes = [];
  const reachedResponsibilities = [];
  const reachedWorld = [];
  const reachedRepresentations = [];

  while (queueUp.length > 0) {
    const cur = queueUp.shift();
    if (cur.depth >= 6) continue;
    const nextEdges = [];
    for (const r of index.outgoing.get(cur.id) || []) {
      if (upwardPredicates.has(r.predicate)) nextEdges.push({ nextId: r.target, rel: r });
    }
    for (const r of index.incoming.get(cur.id) || []) {
      if (reverseUpwardPredicates.has(r.predicate)) nextEdges.push({ nextId: r.source, rel: r });
    }
    for (const { nextId } of nextEdges) {
      if (visitedUp.has(nextId)) continue;
      visitedUp.add(nextId);
      const targetNode = index.nodesById.get(nextId);
      if (!targetNode) continue;
      const entry = { node: targetNode, depth: cur.depth + 1 };
      if (targetNode.kind === "Purpose") reachedPurposes.push(entry);
      else if (targetNode.kind === "Responsibility") reachedResponsibilities.push(entry);
      else if (targetNode.stratum === "L0_WORLD") reachedWorld.push(entry);
      else if (targetNode.kind === "InformationRepresentation") reachedRepresentations.push(entry);
      queueUp.push({ id: nextId, depth: cur.depth + 1, path: [...cur.path, nextId] });
    }
  }

  // 2. Properties supported / threatened (Guarantees + causalRole + Threats + Assumptions)
  const guaranteesMap = new Map();
  const threats = new Map();
  const assumptions = new Map();

  // Direct & 2-hop scan for guarantees linked to this node
  const gQueue = [{ id: nodeId, role: null, depth: 0 }];
  const gSeen = new Set([nodeId]);
  while (gQueue.length > 0) {
    const { id, role, depth } = gQueue.shift();
    if (depth >= 4) continue;
    for (const r of index.outgoing.get(id) || []) {
      const t = index.nodesById.get(r.target);
      if (!t) continue;
      const effRole = r.causalRole || role;
      if (t.kind === "Guarantee" && ["guarantees", "contributesTo", "requires", "inducesGuarantee", "constrainsGuarantee", "threatens", "conditions", "verifies", "supports"].includes(r.predicate)) {
        if (!guaranteesMap.has(t.id)) {
          guaranteesMap.set(t.id, { node: t, predicate: r.predicate, causalRole: effRole || null, depth: depth + 1 });
        }
      } else if (["implements", "contributesTo", "decomposesInto"].includes(r.predicate) && !gSeen.has(t.id)) {
        gSeen.add(t.id);
        gQueue.push({ id: t.id, role: effRole, depth: depth + 1 });
      }
      if (t.kind === "ThreatOrFailureMode") threats.set(t.id, { node: t, predicate: r.predicate });
    }
    for (const r of index.incoming.get(id) || []) {
      const s = index.nodesById.get(r.source);
      if (!s) continue;
      if (s.kind === "ThreatOrFailureMode") threats.set(s.id, { node: s, predicate: r.predicate });
      if (s.kind === "Assumption") assumptions.set(s.id, { node: s, predicate: r.predicate });
      if (s.kind === "Guarantee" && r.predicate === "decomposesInto" && !guaranteesMap.has(s.id)) {
        guaranteesMap.set(s.id, { node: s, predicate: "parentGuarantee", causalRole: null, depth: depth + 1 });
      }
    }
  }
  if (node.kind === "Guarantee") {
    guaranteesMap.set(node.id, { node, predicate: "self", causalRole: null, depth: 0 });
  }

  // 3. Proofs (Evidence) & Epistemic Findings linked to this node or its Guarantees
  const proofs = new Map();
  const findings = new Map();
  const targetIdsForProofs = new Set([nodeId, ...guaranteesMap.keys()]);

  for (const tid of targetIdsForProofs) {
    for (const r of index.incoming.get(tid) || []) {
      const s = index.nodesById.get(r.source);
      if (!s) continue;
      if (s.kind === "Evidence" && ["verifies", "supports"].includes(r.predicate)) {
        proofs.set(s.id, { node: s, predicate: r.predicate, viaId: tid });
      }
      if (s.kind === "EpistemicFinding" && ["highlightsFinding", "contradicts"].includes(r.predicate)) {
        findings.set(s.id, { node: s, predicate: r.predicate, viaId: tid });
      }
    }
    for (const r of index.outgoing.get(tid) || []) {
      const t = index.nodesById.get(r.target);
      if (!t) continue;
      if (t.kind === "EpistemicFinding" || r.predicate === "contradicts") {
        findings.set(t.id, { node: t, predicate: r.predicate, viaId: tid });
      }
    }
  }
  // Also match Evidence where attributes.testedMechanismIds includes nodeId
  for (const cand of index.byStratum.get("TRANSVERSE") || []) {
    if (cand.kind === "Evidence") {
      const tested = (cand.attributes && cand.attributes.testedMechanismIds) || [];
      if (tested.includes(nodeId)) {
        proofs.set(cand.id, { node: cand, predicate: "testedMechanism", viaId: nodeId });
      }
    }
  }

  // Direct 1-hop neighborhood for interactive SVG
  const directOut = (index.outgoing.get(nodeId) || []).map((r) => ({
    relation: r,
    neighbor: index.nodesById.get(r.target),
    direction: "out",
  }));
  const directIn = (index.incoming.get(nodeId) || []).map((r) => ({
    relation: r,
    neighbor: index.nodesById.get(r.source),
    direction: "in",
  }));

  return {
    node,
    why: {
      world: reachedWorld,
      purposes: reachedPurposes,
      responsibilities: reachedResponsibilities,
      representations: reachedRepresentations,
    },
    properties: {
      guarantees: Array.from(guaranteesMap.values()),
      threats: Array.from(threats.values()),
      assumptions: Array.from(assumptions.values()),
    },
    proofs: Array.from(proofs.values()),
    findings: Array.from(findings.values()),
    neighbors: { out: directOut, in: directIn },
  };
}

/**
 * Blast-radius propagation answering: "What is at risk if we modify or break startNodeId?"
 * Separates CONSTITUTIVE_NECESSARY impact from ACCELERATING_OPTIMIZATION impact.
 */
export function computeBlastRadius(index, startNodeId) {
  const start = index.nodesById.get(startNodeId);
  if (!start) return null;

  const visited = new Map([[startNodeId, { depth: 0, impactClass: "ORIGIN", viaPredicate: "self" }]]);
  const queue = [{ id: startNodeId, depth: 0, impactClass: "CONSTITUTIVE" }];

  const forwardImpactPreds = new Set([
    "implements",
    "contributesTo",
    "guarantees",
    "mitigates",
    "conditions",
    "threatens",
    "constrainsGuarantee",
    "inducesGuarantee",
    "stewards",
  ]);
  const reverseImpactPreds = new Set(["dependsOn", "requires", "derivesFromAuthority", "decomposesInto"]);

  while (queue.length > 0) {
    const cur = queue.shift();
    if (cur.depth >= 6) continue;

    const candidates = [];
    for (const r of index.outgoing.get(cur.id) || []) {
      if (forwardImpactPreds.has(r.predicate)) {
        const nextClass =
          r.causalRole === "ACCELERATING_OPTIMIZATION" || cur.impactClass === "OPTIMIZATION_ONLY"
            ? "OPTIMIZATION_ONLY"
            : "CONSTITUTIVE";
        candidates.push({ nextId: r.target, predicate: r.predicate, impactClass: nextClass });
      }
    }
    for (const r of index.incoming.get(cur.id) || []) {
      if (reverseImpactPreds.has(r.predicate)) {
        candidates.push({ nextId: r.source, predicate: `${r.predicate}⁻¹`, impactClass: cur.impactClass });
      }
    }

    for (const c of candidates) {
      const existing = visited.get(c.nextId);
      // Constitutive impact dominates optimization-only if multiple paths exist
      if (!existing || (existing.impactClass === "OPTIMIZATION_ONLY" && c.impactClass === "CONSTITUTIVE")) {
        visited.set(c.nextId, { depth: cur.depth + 1, impactClass: c.impactClass, viaPredicate: c.predicate });
        queue.push({ id: c.nextId, depth: cur.depth + 1, impactClass: c.impactClass });
      }
    }
  }

  const impacted = {
    origin: start,
    constitutiveGuarantees: [],
    optimizationGuarantees: [],
    responsibilities: [],
    representations: [],
    capabilities: [],
    mechanismsAndUnits: [],
  };

  for (const [id, meta] of visited.entries()) {
    if (id === startNodeId) continue;
    const n = index.nodesById.get(id);
    if (!n) continue;
    const rec = { node: n, ...meta };
    if (n.kind === "Guarantee") {
      if (meta.impactClass === "OPTIMIZATION_ONLY") impacted.optimizationGuarantees.push(rec);
      else impacted.constitutiveGuarantees.push(rec);
    } else if (n.kind === "Responsibility") {
      impacted.responsibilities.push(rec);
    } else if (n.kind === "InformationRepresentation") {
      impacted.representations.push(rec);
    } else if (n.kind === "Capability") {
      impacted.capabilities.push(rec);
    } else if (n.kind === "DesignConstruct" || n.kind === "ImplementationUnit") {
      impacted.mechanismsAndUnits.push(rec);
    }
  }

  return impacted;
}

/**
 * Epistemic Radar: surfaces unknowns, contradictions, findings, weak guarantees,
 * implicit assumptions, and dirty working-tree overlay assertions.
 */
export function getEpistemicRadar(index) {
  const contradicted = [];
  const unknowns = [];
  const findings = [];
  const nonVerifiedGuarantees = [];
  const implicitAssumptions = [];
  const overlayNodes = [];

  for (const n of index.nodesById.values()) {
    if (n.epistemicStatus === "CONTRADICTED") contradicted.push(n);
    if (n.epistemicStatus === "UNKNOWN") unknowns.push(n);
    if (n.kind === "EpistemicFinding") findings.push(n);
    if (n.kind === "Guarantee" && n.satisfactionPosture !== "VERIFIED_IN_SCOPE") {
      nonVerifiedGuarantees.push(n);
    }
    if (n.kind === "Assumption" && n.attributes && n.attributes.explicitness === "IMPLICIT") {
      implicitAssumptions.push(n);
    }
    if ((n.provenance || []).some((p) => p.workingTreeState === "UNCOMMITTED_OVERLAY")) {
      overlayNodes.push(n);
    }
  }

  findings.sort((a, b) => {
    const sa = SEVERITY_RANK[(a.attributes && a.attributes.severity) || "LOW"] ?? 9;
    const sb = SEVERITY_RANK[(b.attributes && b.attributes.severity) || "LOW"] ?? 9;
    return sa - sb;
  });

  return {
    contradicted,
    unknowns,
    findings,
    nonVerifiedGuarantees,
    implicitAssumptions,
    overlayNodes,
  };
}

export function searchNodes(index, query) {
  const q = (query || "").trim().toLowerCase();
  if (!q) return [];
  const results = [];
  for (const n of index.nodesById.values()) {
    const hay = `${n.id} ${n.title} ${n.description} ${(n.domainTags || []).join(" ")}`.toLowerCase();
    if (hay.includes(q)) results.push(n);
  }
  return results.slice(0, 40);
}
