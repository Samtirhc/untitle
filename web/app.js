const DATA_BASE = "../data";

let allArticles = [];
let graphData = null;
let currentGraphMode = "mode1_topic_entity";
let nodePositions = [];

async function init() {
  setupTabs();
  setupFilters();
  setupGraphControls();
  await loadData();
}

async function loadData() {
  try {
    const [newsRes, graphRes] = await Promise.all([
      fetch(`${DATA_BASE}/analyzed_news.json`),
      fetch(`${DATA_BASE}/knowledge_graph.json`),
    ]);

    if (newsRes.ok) {
      const newsJson = await newsRes.json();
      allArticles = newsJson.articles || [];
      document.getElementById("last-updated").textContent =
        `อัปเดตล่าสุด: ${new Date(newsJson.analyzed_at).toLocaleString("th-TH")}`;
      renderFeed();
    }

    if (graphRes.ok) {
      graphData = await graphRes.json();
      renderGraph();
    }
  } catch (err) {
    document.getElementById("last-updated").textContent =
      "ไม่สามารถโหลดข้อมูลได้ (กรุณาเปิดผ่าน HTTP server)";
    console.error(err);
  }
}

function setupTabs() {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".view-section").forEach((s) => s.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById(`view-${btn.dataset.view}`).classList.add("active");
      if (btn.dataset.view === "graph") {
        renderGraph();
      }
    });
  });
}

function setupFilters() {
  const searchInput = document.getElementById("search-input");
  const regionSel = document.getElementById("filter-region");
  const catSel = document.getElementById("filter-category");
  const credRange = document.getElementById("filter-credibility");
  const credVal = document.getElementById("cred-val");

  const onUpdate = () => {
    credVal.textContent = credRange.value;
    renderFeed();
  };

  searchInput.addEventListener("input", onUpdate);
  regionSel.addEventListener("change", onUpdate);
  catSel.addEventListener("change", onUpdate);
  credRange.addEventListener("input", onUpdate);
}

function renderFeed() {
  const query = document.getElementById("search-input").value.trim().toLowerCase();
  const region = document.getElementById("filter-region").value;
  const category = document.getElementById("filter-category").value;
  const minCred = Number(document.getElementById("filter-credibility").value);

  const filtered = allArticles.filter((art) => {
    if (region !== "ALL" && art.region !== region) return false;
    if (category !== "ALL" && art.category !== category) return false;
    if ((art.credibility_score || 0) < minCred) return false;
    if (window.matchesDateFilter && !window.matchesDateFilter(art.published_at)) return false; ใน renderFeed()
    

    if (query) {
      const searchable = [
        art.title,
        art.snippet,
        art.source,
        ...(art.entities || []),
        ...(art.related_entities || []),
      ]
        .join(" ")
        .toLowerCase();
      if (!searchable.includes(query)) return false;
    }
    return true;
  });

  document.getElementById("news-count").textContent =
    `แสดง ${filtered.length} จาก ${allArticles.length} ข่าว (เรียงตาม Ranking Score)`;

  const listEl = document.getElementById("news-list");
  listEl.innerHTML = filtered
    .map((art) => {
      const cred = Math.round(art.credibility_score || 0);
      const credClass = cred >= 75 ? "cred-high" : cred >= 55 ? "cred-mid" : "cred-low";
      const ents = [...(art.entities || []), ...(art.related_entities || [])].slice(0, 4);
      const dateStr = art.published_at
        ? new Date(art.published_at).toLocaleString("th-TH")
        : "";

      return `
        <article class="news-card">
          <div class="news-body">
            <div class="badges">
              <span class="badge ${credClass}">Credibility: ${cred}</span>
              <span class="badge">${art.region}</span>
              <span class="badge">${art.category}</span>
            </div>
            <h2 class="news-title">
              <a href="${art.url}" target="_blank" rel="noopener noreferrer">${escapeHtml(art.title)}</a>
            </h2>
            ${art.snippet ? `<p class="news-snippet">${escapeHtml(art.snippet)}</p>` : ""}
            ${ents.length ? `<div class="news-entities">Entities: ${escapeHtml(ents.join(", "))}</div>` : ""}
            <div class="news-footer">
              <span>${escapeHtml(art.source)}</span>
              <span>${dateStr}</span>
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

function setupGraphControls() {
  document.querySelectorAll(".mode-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".mode-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      currentGraphMode = btn.dataset.mode;
      renderGraph();
    });
  });

  const canvas = document.getElementById("graph-canvas");
  canvas.addEventListener("click", (e) => {
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const hit = nodePositions.find(
      (n) => Math.abs(n.x - x) <= 58 && Math.abs(n.y - y) <= 36
    );
    if (hit) {
      showInspector(hit);
    }
  });
}

function renderGraph() {
  if (!graphData) return;
  const modeObj = graphData[currentGraphMode] || { nodes: [], edges: [] };
  const nodes = modeObj.nodes || [];
  const edges = modeObj.edges || [];

  const statusEl = document.getElementById("graph-status");
  statusEl.textContent = `${nodes.length} nodes, ${edges.length} links` +
    (modeObj.status ? ` (${modeObj.status})` : "");

  const canvas = document.getElementById("graph-canvas");
  const parent = canvas.parentElement;
  canvas.width = parent.clientWidth;
  canvas.height = parent.clientHeight;
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  if (!nodes.length) return;

  const cx = canvas.width / 2;
  const cy = canvas.height / 2;
  const rx = Math.max(cx - 85, 80);
  const ry = Math.max(cy - 65, 80);

  nodePositions = nodes.map((n, i) => {
    const angle = (2 * Math.PI * i) / nodes.length;
    const styleTypes = ["polaroid", "note", "postit"];
    return {
      ...n,
      x: cx + rx * Math.cos(angle),
      y: cy + ry * Math.sin(angle),
      tilt: ((i % 5) - 2) * 0.04,
      cardType: styleTypes[i % styleTypes.length],
      pinYOffset: -24,
    };
  });

  const posMap = Object.fromEntries(nodePositions.map((n) => [n.id, n]));

  // Draw red strings connecting pushpins
  edges.forEach((edge) => {
    const src = posMap[edge.source];
    const tgt = posMap[edge.target];
    if (!src || !tgt) return;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(src.x, src.y + src.pinYOffset);
    ctx.lineTo(tgt.x, tgt.y + tgt.pinYOffset);
    ctx.strokeStyle = currentGraphMode === "mode2_cause_effect" ? "#dc2626" : "#b91c1c";
    ctx.lineWidth = 2;
    ctx.shadowColor = "rgba(0,0,0,0.35)";
    ctx.shadowBlur = 3;
    ctx.stroke();
    ctx.restore();
  });

  // Draw evidence cards (Polaroid, Torn Note, Yellow Post-it) + Red Pushpins
  nodePositions.forEach((n) => {
    ctx.save();
    ctx.translate(n.x, n.y);
    ctx.rotate(n.tilt);

    const w = 110;
    const h = 58;
    ctx.shadowColor = "rgba(0,0,0,0.4)";
    ctx.shadowBlur = 6;
    ctx.shadowOffsetY = 3;

    if (n.cardType === "polaroid") {
      ctx.fillStyle = "#f8fafc";
      ctx.fillRect(-w / 2, -h / 2, w, h);
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(-w / 2 + 6, -h / 2 + 6, w - 12, h - 22);
    } else if (n.cardType === "postit") {
      ctx.fillStyle = "#fef08a";
      ctx.fillRect(-w / 2, -h / 2, w, h);
    } else {
      ctx.fillStyle = "#f1f5f9";
      ctx.fillRect(-w / 2, -h / 2, w, h);
    }

    ctx.shadowColor = "transparent";
    ctx.fillStyle = n.cardType === "polaroid" ? "#f8fafc" : "#1e293b";
    ctx.font = "bold 10px system-ui, sans-serif";
    const shortLabel = n.label.slice(0, 18) + (n.label.length > 18 ? "..." : "");
    ctx.fillText(shortLabel, -w / 2 + 8, n.cardType === "polaroid" ? h / 2 - 5 : 4);

    if (n.cardType === "polaroid") {
      ctx.fillStyle = "#0f172a";
      ctx.font = "9px system-ui, sans-serif";
      ctx.fillText(`${n.region} • ${n.category}`, -w / 2 + 8, h / 2 - 5);
    }
    ctx.restore();

    // Red Pushpin at top center of card
    ctx.save();
    ctx.beginPath();
    ctx.arc(n.x, n.y + n.pinYOffset, 6, 0, 2 * Math.PI);
    ctx.fillStyle = "#ef4444";
    ctx.fill();
    ctx.strokeStyle = "#7f1d1d";
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.restore();
  });
}

function showInspector(node) {
  const modeObj = graphData[currentGraphMode] || { edges: [] };
  const relatedEdges = (modeObj.edges || []).filter(
    (e) => e.source === node.id || e.target === node.id
  );
  const inspector = document.getElementById("node-inspector");
  document.getElementById("inspector-title").textContent = node.label;
  document.getElementById("inspector-meta").textContent =
    `Region: ${node.region} | Category: ${node.category}`;
  document.getElementById("inspector-edges").innerHTML = relatedEdges.length
    ? relatedEdges.map((e) => `<li>${escapeHtml(e.reason || "Connected")}</li>`).join("")
    : "<li>ไม่มีเส้นเชื่อมโยงในโหมดนี้</li>";
  inspector.classList.remove("hidden");
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

init();
