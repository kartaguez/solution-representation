import {
  buildGraphIndex,
  explainNode,
  computeBlastRadius,
  getEpistemicRadar,
  searchNodes,
} from "./graphEngine.js";

let currentIndex = null;
let currentView = "explorer";
let currentEntryStratum = "L1_PURPOSE";
let selectedNodeId = null;
let blastNodeId = null;
let selectedScenarioId = null;

function esc(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function epistemicBadge(status) {
  const cls =
    status === "CONTRADICTED"
      ? "badge-err"
      : status === "UNKNOWN" || status === "HYPOTHETICAL"
        ? "badge-warn"
        : status === "OBSERVED_EXECUTABLE"
          ? "badge-ok"
          : status === "INFERRED"
            ? "badge-purple"
            : "badge-primary";
  return `<span class="badge ${cls}">${esc(status)}</span>`;
}

function postureBadge(posture) {
  if (!posture) return "";
  const cls =
    posture === "VERIFIED_IN_SCOPE"
      ? "badge-ok"
      : posture === "REFUTED"
        ? "badge-err"
        : "badge-warn";
  return `<span class="badge ${cls}">${esc(posture)}</span>`;
}

function causalRoleBadge(role) {
  if (!role) return "";
  const cls =
    role === "CONSTITUTIVE_NECESSARY"
      ? "badge-err"
      : role === "ACCELERATING_OPTIMIZATION"
        ? "badge-warn"
        : "badge-ok";
  return `<span class="badge ${cls}">${esc(role)}</span>`;
}

function selectAndOpenNode(nodeId) {
  if (!currentIndex || !currentIndex.nodesById.has(nodeId)) return;
  selectedNodeId = nodeId;
  const node = currentIndex.nodesById.get(nodeId);
  if (["L1_PURPOSE", "L2_RESPONSIBILITY", "L3_GUARANTEE", "L5_DESIGN", "L6_IMPLEMENTATION"].includes(node.stratum)) {
    currentEntryStratum = node.stratum;
    if (node.stratum === "L6_IMPLEMENTATION" && node.attributes?.anchorRole === "STRUCTURAL_CONTAINER") {
      document.getElementById("l6-anchors-only").checked = false;
    }
  }
  switchView("explorer");
  renderEntryList();
  renderNodeDetail();
}

function switchView(view) {
  currentView = view;
  ["explorer", "radar", "scenarios", "blast", "representations"].forEach((v) => {
    document.getElementById("view-" + v).classList.toggle("hidden", v !== view);
  });
  document.querySelectorAll("#main-nav button").forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-view") === view);
  });
  if (view === "radar") renderRadar();
  if (view === "scenarios") renderScenarios();
  if (view === "blast") renderBlast();
  if (view === "representations") renderRepresentations();
}

function renderHeaderAndKpis() {
  const m = currentIndex.model;
  const repo = m.metadata.subjectRepository || {};
  document.getElementById("solution-title").textContent = m.metadata.solutionName || m.metadata.modelId;
  document.getElementById("solution-summary").textContent = m.metadata.summary || "";
  document.getElementById("meta-badges").innerHTML = `
    <span class="badge badge-primary">SRM ${esc(m.schemaVersion)}</span>
    <span class="badge">Git: ${esc((repo.gitRevision || "").slice(0, 10))}</span>
    ${repo.workingTreeOverlay ? `<span class="badge badge-warn">Overlay local non commis détecté</span>` : `<span class="badge badge-ok">Arbre Git propre</span>`}
  `;

  const radar = getEpistemicRadar(currentIndex);
  const gNodes = currentIndex.byStratum.get("L3_GUARANTEE") || [];
  const verifiedG = gNodes.filter((g) => g.satisfactionPosture === "VERIFIED_IN_SCOPE").length;
  const kpis = [
    { val: currentIndex.nodesById.size, lbl: "Nœuds du graphe" },
    { val: (m.relations || []).length, lbl: "Relations typées" },
    { val: `${verifiedG}/${gNodes.length}`, lbl: "Garanties VERIFIED_IN_SCOPE" },
    { val: radar.findings.length, lbl: "Anomalies (EpistemicFindings)" },
    { val: radar.contradicted.length, lbl: "Contradictions actives" },
    { val: radar.unknowns.length, lbl: "Zones UNKNOWN" },
    { val: currentIndex.scenarios.length, lbl: "Parcours causaux" },
  ];
  document.getElementById("kpi-strip").innerHTML = kpis
    .map((k) => `<div class="kpi-card"><div class="val">${esc(k.val)}</div><div class="lbl">${esc(k.lbl)}</div></div>`)
    .join("");
}

function renderEntryList() {
  document.querySelectorAll("#entry-buttons button").forEach((b) => {
    b.classList.toggle("active", b.getAttribute("data-entry") === currentEntryStratum);
  });
  const toggleWrap = document.getElementById("l6-anchor-toggle-wrap");
  toggleWrap.classList.toggle("hidden", currentEntryStratum !== "L6_IMPLEMENTATION");
  const anchorsOnly = document.getElementById("l6-anchors-only").checked;

  let list = currentIndex.byStratum.get(currentEntryStratum) || [];
  if (currentEntryStratum === "L6_IMPLEMENTATION" && anchorsOnly) {
    list = list.filter((n) => n.attributes?.anchorRole === "CAUSAL_ANCHOR");
  }

  const container = document.getElementById("entry-list");
  container.innerHTML = list
    .map(
      (n) => `
      <button class="node-item ${n.id === selectedNodeId ? "selected" : ""}" data-node-id="${esc(n.id)}">
        <div>${epistemicBadge(n.epistemicStatus)}${postureBadge(n.satisfactionPosture)}</div>
        <div style="font-weight:600;margin:2px 0;">${esc(n.title)}</div>
        <div class="mono small muted">${esc(n.id)} · ${esc(n.kind)}</div>
      </button>`
    )
    .join("");

  container.querySelectorAll("button[data-node-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      selectedNodeId = btn.getAttribute("data-node-id");
      renderEntryList();
      renderNodeDetail();
    });
  });
}

function renderNeighborhoodSvg(exp) {
  const inItems = exp.neighbors.in.slice(0, 7);
  const outItems = exp.neighbors.out.slice(0, 7);
  const rows = Math.max(inItems.length, outItems.length, 1);
  const h = Math.max(170, rows * 44 + 40);
  const w = 820;
  const cx = 410;
  const cy = h / 2;

  const lines = [];
  const boxes = [];

  inItems.forEach((item, idx) => {
    const y = 30 + idx * 42;
    lines.push(`<line x1="255" y1="${y + 14}" x2="${cx - 105}" y2="${cy}" stroke="#475569" stroke-width="1.3" />`);
    lines.push(`<text x="275" y="${(y + 14 + cy) / 2}" fill="#94a3b8" font-size="11" font-family="monospace">${esc(item.relation.predicate)}</text>`);
    boxes.push(`
      <g class="svg-node" data-node-id="${esc(item.neighbor.id)}" style="cursor:pointer;">
        <rect x="10" y="${y}" width="245" height="28" rx="6" fill="#1e293b" stroke="#38bdf8" stroke-width="1" />
        <text x="18" y="${y + 18}" fill="#f8fafc" font-size="11.5">${esc(item.neighbor.title.slice(0, 33))}</text>
      </g>`);
  });

  outItems.forEach((item, idx) => {
    const y = 30 + idx * 42;
    const stroke = item.relation.causalRole === "ACCELERATING_OPTIMIZATION" ? "#fbbf24" : "#34d399";
    lines.push(`<line x1="${cx + 105}" y1="${cy}" x2="565" y2="${y + 14}" stroke="${stroke}" stroke-width="1.4" />`);
    lines.push(`<text x="515" y="${(y + 14 + cy) / 2}" fill="${stroke}" font-size="11" font-family="monospace">${esc(item.relation.predicate)}</text>`);
    boxes.push(`
      <g class="svg-node" data-node-id="${esc(item.neighbor.id)}" style="cursor:pointer;">
        <rect x="565" y="${y}" width="245" height="28" rx="6" fill="#1e293b" stroke="${stroke}" stroke-width="1" />
        <text x="573" y="${y + 18}" fill="#f8fafc" font-size="11.5">${esc(item.neighbor.title.slice(0, 33))}</text>
      </g>`);
  });

  boxes.push(`
    <g>
      <rect x="${cx - 105}" y="${cy - 22}" width="210" height="44" rx="8" fill="#0284c7" stroke="#e0f2fe" stroke-width="1.5" />
      <text x="${cx}" y="${cy - 4}" text-anchor="middle" fill="#ffffff" font-size="11" font-family="monospace">${esc(exp.node.id.slice(0, 26))}</text>
      <text x="${cx}" y="${cy + 12}" text-anchor="middle" fill="#e0f2fe" font-size="11.5" font-weight="600">${esc(exp.node.title.slice(0, 26))}</text>
    </g>`);

  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${lines.join("")}${boxes.join("")}</svg>`;
}

function renderNodeDetail() {
  const panel = document.getElementById("node-detail-panel");
  const exp = explainNode(currentIndex, selectedNodeId);
  if (!exp) {
    panel.innerHTML = `<p class="muted">Aucun nœud sélectionné.</p>`;
    return;
  }
  const n = exp.node;
  const attrs = n.attributes || {};
  const env = n.validityEnvelope;

  const chip = (targetNode, extraHtml = "") => `
    <button class="link-chip" data-jump="${esc(targetNode.id)}">
      <div>${epistemicBadge(targetNode.epistemicStatus)}${postureBadge(targetNode.satisfactionPosture)}${extraHtml}</div>
      <div style="font-weight:600;">${esc(targetNode.title)}</div>
      <div class="mono small muted">${esc(targetNode.id)}</div>
    </button>`;

  panel.innerHTML = `
    <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;align-items:start;">
      <div>
        <div>
          <span class="badge">${esc(n.stratum)} · ${esc(n.kind)}</span>
          ${epistemicBadge(n.epistemicStatus)}
          ${postureBadge(n.satisfactionPosture)}
          ${attrs.anchorRole ? `<span class="badge badge-purple">${esc(attrs.anchorRole)}</span>` : ""}
          ${attrs.guaranteeOrigin ? `<span class="badge">${esc(attrs.guaranteeOrigin)}</span>` : ""}
          ${attrs.modality ? `<span class="badge">${esc(attrs.modality)}</span>` : ""}
        </div>
        <h2 style="margin:6px 0 4px;">${esc(n.title)}</h2>
        <div class="mono small muted">${esc(n.id)}</div>
      </div>
      <button class="btn" id="open-blast-from-node">Simuler l'impact (Blast Radius) →</button>
    </div>

    <p style="margin-top:10px;">${esc(n.description)}</p>

    ${attrs.violationCondition ? `<div class="step-card anomaly"><strong>Condition de violation (falsification) :</strong> ${esc(attrs.violationCondition)}</div>` : ""}

    ${Array.isArray(attrs.uncoveredResidual) && attrs.uncoveredResidual.length ? `
      <div class="step-card anomaly">
        <strong>Résidu non couvert par la conjonction des garanties (<code>uncoveredResidual</code>) :</strong>
        <ul style="margin:6px 0 0 18px;">${attrs.uncoveredResidual.map((u) => `<li>${esc(u)}</li>`).join("")}</ul>
      </div>` : ""}

    ${env ? `
      <div class="subcard" style="margin-top:10px;">
        <h3>Enveloppe de validité (ValidityEnvelope)</h3>
        <div class="small"><strong>Périmètre :</strong> ${esc(env.scope)}</div>
        ${env.preconditions?.length ? `<div class="small"><strong>Préconditions :</strong> ${env.preconditions.map(esc).join(" ; ")}</div>` : ""}
        ${env.limits?.length ? `<div class="small"><strong>Limites :</strong> ${env.limits.map(esc).join(" ; ")}</div>` : ""}
        ${env.residualDefeaters?.length ? `<div class="small" style="color:var(--err);"><strong>Defeaters résiduels :</strong> ${env.residualDefeaters.map(esc).join(" ; ")}</div>` : ""}
      </div>` : ""}

    <div class="svg-box">
      <div class="small muted" style="margin-bottom:6px;">Voisinage direct cliquable (${exp.neighbors.in.length} entrants · ${exp.neighbors.out.length} sortants)</div>
      ${renderNeighborhoodSvg(exp)}
    </div>

    <div class="triad-grid">
      <div class="subcard">
        <h3>1. Pourquoi il existe (Téléologie)</h3>
        ${exp.why.purposes.length ? `<div class="small muted">Finalités (L1)</div>${exp.why.purposes.map((x) => chip(x.node)).join("")}` : ""}
        ${exp.why.responsibilities.length ? `<div class="small muted">Responsabilités (L2)</div>${exp.why.responsibilities.map((x) => chip(x.node)).join("")}` : ""}
        ${exp.why.representations.length ? `<div class="small muted">Représentations (L2)</div>${exp.why.representations.slice(0, 4).map((x) => chip(x.node)).join("")}` : ""}
        ${!exp.why.purposes.length && !exp.why.responsibilities.length ? `<p class="small muted">Ce nœud appartient déjà au sommet téléologique ou est une anomalie transversale.</p>` : ""}
      </div>

      <div class="subcard">
        <h3>2. Propriétés &amp; Menaces</h3>
        ${exp.properties.guarantees.length ? exp.properties.guarantees.map((g) => chip(g.node, causalRoleBadge(g.causalRole))).join("") : `<p class="small muted">Aucune garantie directement rattachée.</p>`}
        ${exp.properties.threats.length ? `<div class="small muted">Menaces / Defeaters</div>${exp.properties.threats.map((t) => chip(t.node, `<span class="badge badge-err">${esc(t.predicate)}</span>`)).join("")}` : ""}
        ${exp.properties.assumptions.length ? `<div class="small muted">Hypothèses (Rely)</div>${exp.properties.assumptions.map((a) => chip(a.node)).join("")}` : ""}
      </div>

      <div class="subcard">
        <h3>3. Preuves, Anomalies &amp; Provenance</h3>
        ${exp.proofs.length ? `<div class="small muted">Preuves falsifiables (${exp.proofs.length})</div>${exp.proofs.map((p) => chip(p.node, `<span class="badge badge-ok">${esc(p.predicate)}</span>`)).join("")}` : `<p class="small muted">Aucune preuve directe rattachée.</p>`}
        ${exp.findings.length ? `<div class="small muted">Anomalies &amp; Contradictions</div>${exp.findings.map((f) => chip(f.node, `<span class="badge badge-err">${esc(f.predicate)}</span>`)).join("")}` : ""}
        <div class="small muted" style="margin-top:6px;">Provenance vérifiée (${(n.provenance || []).length})</div>
        ${(n.provenance || []).map((p) => `
          <div class="small mono" style="background:var(--bg);padding:6px 8px;border-radius:6px;border:1px solid var(--border);">
            ${p.workingTreeState === "UNCOMMITTED_OVERLAY" ? `<span class="badge badge-warn">UNCOMMITTED_OVERLAY</span>` : ""}
            <span class="badge">${esc(p.sourceKind)}</span><br/>
            ${esc(p.path || "(déduction)")}${p.startLine ? `:${p.startLine}-${p.endLine || p.startLine}` : ""}
            ${p.note ? `<div class="muted" style="font-family:sans-serif;margin-top:3px;">${esc(p.note)}</div>` : ""}
          </div>`).join("")}
      </div>
    </div>
  `;

  panel.querySelectorAll("[data-jump], .svg-node").forEach((el) => {
    el.addEventListener("click", () => selectAndOpenNode(el.getAttribute("data-jump") || el.getAttribute("data-node-id")));
  });
  document.getElementById("open-blast-from-node").addEventListener("click", () => {
    blastNodeId = selectedNodeId;
    switchView("blast");
  });
}

function renderRadar() {
  const radar = getEpistemicRadar(currentIndex);
  const el = document.getElementById("view-radar");
  const card = (title, items, badgeHtml = "") => `
    <div class="panel">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <h2 style="margin:0;font-size:1rem;">${esc(title)} (${items.length})</h2>
        ${badgeHtml}
      </div>
      <div style="display:flex;flex-direction:column;gap:8px;">
        ${items.length ? items.map((n) => `
          <button class="link-chip" data-jump="${esc(n.id)}">
            <div>${epistemicBadge(n.epistemicStatus)}${postureBadge(n.satisfactionPosture)}${n.attributes?.severity ? `<span class="badge badge-err">${esc(n.attributes.severity)}</span>` : ""}</div>
            <div style="font-weight:600;margin:2px 0;">${esc(n.title)}</div>
            <div class="small muted">${esc(n.description.slice(0, 180))}${n.description.length > 180 ? "…" : ""}</div>
          </button>`).join("") : `<p class="small muted">Aucun élément dans cette catégorie.</p>`}
      </div>
    </div>`;

  el.innerHTML = [
    card("Contradictions actives", radar.contradicted, `<span class="badge badge-err">CONTRADICTED</span>`),
    card("Zones d'ombre & inconnues", radar.unknowns, `<span class="badge badge-warn">UNKNOWN</span>`),
    card("Anomalies de confrontation", radar.findings, `<span class="badge badge-err">EpistemicFinding</span>`),
    card("Garanties non pleinement vérifiées", radar.nonVerifiedGuarantees, `<span class="badge badge-warn">!= VERIFIED_IN_SCOPE</span>`),
    card("Hypothèses implicites exposées", radar.implicitAssumptions, `<span class="badge badge-purple">IMPLICIT</span>`),
    card("Assertions issues de l'overlay local non commis", radar.overlayNodes, `<span class="badge badge-warn">UNCOMMITTED_OVERLAY</span>`),
  ].join("");

  el.querySelectorAll("[data-jump]").forEach((b) => b.addEventListener("click", () => selectAndOpenNode(b.getAttribute("data-jump"))));
}

function renderScenarios() {
  const el = document.getElementById("view-scenarios");
  const scenarios = currentIndex.scenarios;
  if (!scenarios.length) {
    el.innerHTML = `<p class="muted">Ce modèle ne définit pas encore de parcours causaux multi-étapes (<code>scenarios</code>).</p>`;
    return;
  }
  if (!selectedScenarioId || !scenarios.some((s) => s.id === selectedScenarioId)) {
    selectedScenarioId = scenarios[0].id;
  }
  const active = scenarios.find((s) => s.id === selectedScenarioId);

  el.innerHTML = `
    <div class="controls-row" style="margin-bottom:14px;">
      ${scenarios.map((s) => `<button class="btn ${s.id === selectedScenarioId ? "active" : ""}" data-scn="${esc(s.id)}">${esc(s.title)}</button>`).join("")}
    </div>
    <div style="margin-bottom:14px;">
      <span class="badge badge-primary">${esc(active.scenarioKind)}</span>
      <span class="badge mono">${esc(active.id)}</span>
      <h2 style="margin:6px 0 4px;">${esc(active.title)}</h2>
      <p class="muted" style="margin:0;">${esc(active.description)}</p>
    </div>
    <div>
      ${active.steps.map((st) => `
        <div class="step-card ${st.anomalyFlag ? "anomaly" : ""}">
          <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;">
            <strong>Étape ${st.stepNumber} — ${esc(st.actorOrComponent)}</strong>
            <div>
              ${st.anomalyFlag ? `<span class="badge badge-err">ANOMALIE / LIMITE</span>` : ""}
              ${st.nodeId ? `<button class="btn" style="padding:2px 8px;" data-jump="${esc(st.nodeId)}">Nœud : ${esc(st.nodeId)}</button>` : ""}
              ${st.guaranteeAtStakeId ? `<button class="btn" style="padding:2px 8px;" data-jump="${esc(st.guaranteeAtStakeId)}">Garantie : ${esc(st.guaranteeAtStakeId)}</button>` : ""}
            </div>
          </div>
          <p class="small" style="margin:6px 0 3px;"><strong>Action :</strong> ${esc(st.action)}</p>
          <p class="small" style="margin:0;"><strong>Effet observé :</strong> ${esc(st.observedOutcome)}</p>
        </div>`).join("")}
    </div>
  `;

  el.querySelectorAll("[data-scn]").forEach((b) =>
    b.addEventListener("click", () => {
      selectedScenarioId = b.getAttribute("data-scn");
      renderScenarios();
    })
  );
  el.querySelectorAll("[data-jump]").forEach((b) => b.addEventListener("click", () => selectAndOpenNode(b.getAttribute("data-jump"))));
}

function renderBlast() {
  const el = document.getElementById("view-blast");
  const candidates = [
    ...(currentIndex.byStratum.get("L5_DESIGN") || []),
    ...(currentIndex.byStratum.get("L6_IMPLEMENTATION") || []).filter((n) => n.attributes?.anchorRole === "CAUSAL_ANCHOR"),
    ...(currentIndex.byStratum.get("TRANSVERSE") || []).filter((n) => n.kind === "Assumption"),
  ];
  if (!blastNodeId || !currentIndex.nodesById.has(blastNodeId)) {
    blastNodeId = candidates[0]?.id || selectedNodeId;
  }
  const res = computeBlastRadius(currentIndex, blastNodeId);

  const listChips = (items, cls) =>
    items.length
      ? items
          .map(
            (i) => `
            <button class="link-chip" data-jump="${esc(i.node.id)}">
              <span class="badge ${cls}">profondeur ${i.depth} · ${esc(i.viaPredicate)}</span>
              <div style="font-weight:600;">${esc(i.node.title)}</div>
              <div class="mono small muted">${esc(i.node.id)}</div>
            </button>`
          )
          .join("")
      : `<p class="small muted">Aucun impact dans cette classe.</p>`;

  el.innerHTML = `
    <div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:14px;">
      <label class="small muted" style="font-weight:600;">Si l'on modifie ou met en défaut :</label>
      <select id="blast-select" style="min-width:340px;max-width:100%;">
        ${candidates.map((c) => `<option value="${esc(c.id)}" ${c.id === blastNodeId ? "selected" : ""}>[${esc(c.kind)}] ${esc(c.title)} (${esc(c.id)})</option>`).join("")}
      </select>
    </div>
    ${res ? `
      <div class="triad-grid">
        <div class="subcard">
          <h3>Garanties à risque CONSTITUTIF (${res.constitutiveGuarantees.length})</h3>
          <p class="small muted">Modification susceptible de violer la sûreté, l'intégrité ou la complétude.</p>
          ${listChips(res.constitutiveGuarantees, "badge-err")}
        </div>
        <div class="subcard">
          <h3>Garanties en OPTIMISATION seule (${res.optimizationGuarantees.length})</h3>
          <p class="small muted">Dégradation de latence/performance sans rupture d'invariant autoritaire.</p>
          ${listChips(res.optimizationGuarantees, "badge-warn")}
        </div>
        <div class="subcard">
          <h3>Responsabilités &amp; Représentations touchées (${res.responsibilities.length + res.representations.length})</h3>
          ${listChips([...res.responsibilities, ...res.representations], "badge-primary")}
        </div>
      </div>` : ""}
  `;

  document.getElementById("blast-select").addEventListener("change", (e) => {
    blastNodeId = e.target.value;
    renderBlast();
  });
  el.querySelectorAll("[data-jump]").forEach((b) => b.addEventListener("click", () => selectAndOpenNode(b.getAttribute("data-jump"))));
}

function renderRepresentations() {
  const el = document.getElementById("view-representations");
  const reps = (currentIndex.byStratum.get("L2_RESPONSIBILITY") || []).filter((n) => n.kind === "InformationRepresentation");
  const stages = ["ACQUISITION_ACT", "AUTHORITATIVE_STATE", "DERIVED_PROJECTION"];

  el.innerHTML = `
    <h2 style="margin-top:0;">Chaîne Sémiotique des Représentations &amp; Régimes d'Autorité (${reps.length})</h2>
    <div class="triad-grid">
      ${stages
        .map((st) => {
          const items = reps.filter((r) => r.attributes?.representationStage === st);
          return `
            <div class="subcard">
              <h3>${esc(st)} (${items.length})</h3>
              ${items
                .map(
                  (r) => `
                  <button class="link-chip" data-jump="${esc(r.id)}">
                    <div>${epistemicBadge(r.epistemicStatus)}</div>
                    <div style="font-weight:600;margin:2px 0;">${esc(r.title)}</div>
                    <div class="small muted"><strong>Autorité :</strong> ${esc(r.attributes?.authorityPolicy || "—")}</div>
                    ${r.attributes?.freshnessRegime ? `<div class="small muted"><strong>Fraîcheur :</strong> ${esc(r.attributes.freshnessRegime)}</div>` : ""}
                  </button>`
                )
                .join("")}
            </div>`;
        })
        .join("")}
    </div>
  `;
  el.querySelectorAll("[data-jump]").forEach((b) => b.addEventListener("click", () => selectAndOpenNode(b.getAttribute("data-jump"))));
}

function loadModelObject(modelObj) {
  currentIndex = buildGraphIndex(modelObj);
  currentEntryStratum = "L1_PURPOSE";
  const firstPurpose = (currentIndex.byStratum.get("L1_PURPOSE") || [])[0];
  selectedNodeId = firstPurpose ? firstPurpose.id : modelObj.nodes[0]?.id;
  blastNodeId = null;
  selectedScenarioId = null;
  renderHeaderAndKpis();
  renderEntryList();
  renderNodeDetail();
  if (currentView !== "explorer") switchView(currentView);
}

async function fetchAndLoad(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status} on ${url}`);
  const data = await res.json();
  loadModelObject(data);
}

// Event wiring
document.querySelectorAll("#main-nav button").forEach((b) => {
  b.addEventListener("click", () => switchView(b.getAttribute("data-view")));
});

document.querySelectorAll("#entry-buttons button").forEach((b) => {
  b.addEventListener("click", () => {
    currentEntryStratum = b.getAttribute("data-entry");
    renderEntryList();
  });
});

document.getElementById("l6-anchors-only").addEventListener("change", renderEntryList);

document.getElementById("dataset-select").addEventListener("change", (e) => {
  fetchAndLoad(e.target.value).catch((err) => {
    document.getElementById("solution-title").textContent = "Erreur de chargement";
    document.getElementById("solution-summary").textContent = String(err);
  });
});

document.getElementById("file-upload").addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const text = await file.text();
  loadModelObject(JSON.parse(text));
});

document.getElementById("global-search").addEventListener("input", (e) => {
  const wrap = document.getElementById("search-results");
  const matches = searchNodes(currentIndex, e.target.value);
  if (!matches.length) {
    wrap.classList.add("hidden");
    wrap.innerHTML = "";
    return;
  }
  wrap.classList.remove("hidden");
  wrap.innerHTML = matches
    .slice(0, 12)
    .map((m) => `<button class="btn" data-jump="${esc(m.id)}">${esc(m.id)} — ${esc(m.title.slice(0, 38))}</button>`)
    .join("");
  wrap.querySelectorAll("[data-jump]").forEach((b) =>
    b.addEventListener("click", () => {
      wrap.classList.add("hidden");
      document.getElementById("global-search").value = "";
      selectAndOpenNode(b.getAttribute("data-jump"));
    })
  );
});

// Initial load
fetchAndLoad(document.getElementById("dataset-select").value).catch((err) => {
  document.getElementById("solution-title").textContent = "Erreur de chargement initial";
  document.getElementById("solution-summary").textContent =
    "Lancez un serveur HTTP local à la racine du workspace (ex. python3 -m http.server 8765) puis ouvrez /prototype/ — détail : " + err;
});
