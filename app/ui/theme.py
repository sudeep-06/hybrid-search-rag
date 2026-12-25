"""Visual theme and static HTML blocks (Apple-inspired, calm light UI)."""

from __future__ import annotations

CSS = """
:root {
  --bg: #f5f5f7;
  --surface: #ffffff;
  --ink: #1d1d1f;
  --muted: #6e6e73;
  --subtle: #86868b;
  --accent: #0071e3;
  --accent-hover: #0077ed;
  --border: rgba(0, 0, 0, 0.07);
}
html, body, .stApp {
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text",
    "Helvetica Neue", "Segoe UI", Roboto, sans-serif;
  color: var(--ink);
}
.stApp {
  background:
    radial-gradient(1100px 520px at 50% -8%, rgba(0, 113, 227, 0.12), transparent 62%),
    radial-gradient(900px 500px at 92% 8%, rgba(118, 92, 255, 0.08), transparent 60%),
    var(--bg);
}
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer,
[data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {
  display: none !important;
}
.block-container, [data-testid="stMainBlockContainer"] {
  max-width: 1180px;
  margin: 0 auto;
  padding-top: 1.3rem;
  padding-bottom: 4rem;
}
h1, h2, h3, h4 { font-family: inherit; color: var(--ink); letter-spacing: -0.02em; }
a { color: var(--accent); }

/* Brand + navigation */
.brand { display: flex; align-items: center; gap: 0.6rem; font-weight: 700; font-size: 1.12rem; letter-spacing: -0.025em; }
.brand svg { display: block; }
.stButton button {
  border-radius: 980px;
  border: 1px solid rgba(0, 0, 0, 0.1);
  background: rgba(255, 255, 255, 0.9);
  color: var(--ink);
  font-weight: 600;
  padding: 0.5rem 1.05rem;
  min-height: 2.45rem;
  transition: transform 0.15s ease, box-shadow 0.2s ease, background 0.2s ease, border-color 0.2s ease;
}
.stButton button:hover {
  border-color: rgba(0, 0, 0, 0.18);
  background: #ffffff;
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.07);
  color: var(--ink);
}
.stButton button:active { transform: scale(0.98); }
button[data-testid="stBaseButton-primary"], .stButton button[kind="primary"] {
  background: var(--accent) !important;
  border-color: var(--accent) !important;
  color: #ffffff !important;
  box-shadow: 0 8px 20px rgba(0, 113, 227, 0.25);
}
button[data-testid="stBaseButton-primary"]:hover, .stButton button[kind="primary"]:hover {
  background: var(--accent-hover) !important;
  border-color: var(--accent-hover) !important;
  color: #ffffff !important;
  box-shadow: 0 10px 24px rgba(0, 113, 227, 0.32);
}
button[data-testid="stBaseButton-primary"]:focus:not(:active),
button[data-testid="stBaseButton-secondary"]:focus:not(:active) {
  color: inherit;
}
button[data-testid="stBaseButton-primary"]:focus:not(:active) { color: #ffffff; }

/* Hero */
.hero { text-align: center; padding: 3.1rem 0 0.4rem; }
.hero .eyebrow {
  display: inline-block;
  font-size: 0.76rem; font-weight: 650; letter-spacing: 0.14em; text-transform: uppercase;
  color: var(--accent); background: rgba(0, 113, 227, 0.08);
  border: 1px solid rgba(0, 113, 227, 0.14);
  padding: 0.4rem 0.9rem; border-radius: 999px; margin-bottom: 1.3rem;
}
.hero h1 {
  font-size: clamp(2.7rem, 6.2vw, 4.7rem);
  line-height: 1.04; letter-spacing: -0.045em; font-weight: 700;
  margin: 0 auto 1.15rem; max-width: 980px;
}
.hero h1 .grad {
  background: linear-gradient(90deg, #0071e3 0%, #5856d6 48%, #af52de 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.hero p.sub {
  font-size: clamp(1.05rem, 1.8vw, 1.28rem); line-height: 1.5;
  color: var(--muted); max-width: 720px; margin: 0 auto; font-weight: 400;
}

/* Provider strip */
.provider-block { text-align: center; margin-top: 3rem; }
.provider-block .caption { color: var(--subtle); font-size: 0.85rem; margin-bottom: 0.85rem; }
.provider-pills { display: flex; flex-wrap: wrap; gap: 0.55rem; justify-content: center; }
.provider-pill {
  background: rgba(255, 255, 255, 0.75); border: 1px solid var(--border);
  padding: 0.45rem 0.85rem; border-radius: 999px; font-size: 0.85rem;
  font-weight: 550; color: #3a3a3c; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.03);
}

/* Feature cards */
.feature-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 1.1rem; margin-top: 3rem;
}
.feature-card {
  background: rgba(255, 255, 255, 0.82);
  -webkit-backdrop-filter: blur(18px); backdrop-filter: blur(18px);
  border: 1px solid rgba(0, 0, 0, 0.06); border-radius: 24px;
  padding: 1.6rem; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.04);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.feature-card:hover { transform: translateY(-3px); box-shadow: 0 16px 40px rgba(0, 0, 0, 0.07); }
.feature-icon {
  width: 2.6rem; height: 2.6rem; border-radius: 14px;
  background: linear-gradient(135deg, #e8f1ff, #f3edff); color: var(--accent);
  display: flex; align-items: center; justify-content: center; margin-bottom: 1rem;
}
.feature-card h3 { font-size: 1.08rem; font-weight: 650; margin: 0 0 0.45rem; }
.feature-card p { color: var(--muted); font-size: 0.95rem; line-height: 1.55; margin: 0; }

/* Flow panel */
.flow-panel {
  margin-top: 3rem; background: rgba(255, 255, 255, 0.86);
  border: 1px solid rgba(0, 0, 0, 0.06); border-radius: 28px;
  padding: 2rem; box-shadow: 0 14px 40px rgba(0, 0, 0, 0.05);
}
.flow-panel .kicker { color: var(--accent); font-size: 0.78rem; font-weight: 650; letter-spacing: 0.14em; text-transform: uppercase; }
.flow-panel h2 { font-size: clamp(1.7rem, 3vw, 2.3rem); letter-spacing: -0.03em; margin: 0.5rem 0 0.4rem; }
.flow-panel .lead { color: var(--muted); font-size: 1rem; margin: 0 0 1.6rem; max-width: 640px; }
.flow-rail { display: grid; grid-template-columns: repeat(5, 1fr); gap: 0.8rem; }
.flow-step {
  position: relative; padding: 1rem; border-radius: 18px;
  background: #f5f5f7; border: 1px solid rgba(0, 0, 0, 0.04);
}
.flow-num {
  width: 1.75rem; height: 1.75rem; border-radius: 999px; background: var(--accent);
  color: #ffffff; font-size: 0.8rem; font-weight: 700;
  display: flex; align-items: center; justify-content: center; margin-bottom: 0.65rem;
}
.flow-step h4 { font-size: 0.92rem; margin: 0 0 0.3rem; font-weight: 650; }
.flow-step p { font-size: 0.82rem; line-height: 1.45; color: var(--muted); margin: 0; }

/* Dialog content */
.hiw-intro h3 { font-size: 1.5rem; margin: 0 0 0.4rem; letter-spacing: -0.03em; }
.hiw-intro p { color: var(--muted); margin: 0 0 1.1rem; line-height: 1.55; }
.hiw-chain { display: flex; flex-wrap: wrap; align-items: center; gap: 0.45rem; margin: 0 0 1.4rem; }
.hiw-chip { background: #eef4ff; color: #0a4fd0; border-radius: 999px; padding: 0.4rem 0.75rem; font-size: 0.8rem; font-weight: 600; }
.hiw-arrow { color: #a1a1a6; font-size: 0.85rem; }
.timeline { display: flex; flex-direction: column; gap: 0.85rem; margin-bottom: 1.2rem; }
.tl-item {
  display: flex; gap: 0.9rem; align-items: flex-start; background: #f5f5f7;
  border: 1px solid rgba(0, 0, 0, 0.04); border-radius: 18px; padding: 0.95rem 1.05rem;
}
.tl-dot {
  flex: 0 0 auto; width: 1.9rem; height: 1.9rem; border-radius: 999px;
  background: var(--accent); color: #ffffff; font-weight: 700; font-size: 0.85rem;
  display: flex; align-items: center; justify-content: center;
}
.tl-body h4 { margin: 0 0 0.2rem; font-size: 0.98rem; font-weight: 650; }
.tl-body p { margin: 0; color: var(--muted); font-size: 0.88rem; line-height: 1.5; }
.tl-foot { color: var(--subtle); font-size: 0.82rem; line-height: 1.5; }

/* Page headers and stats */
.page-head { margin: 1.2rem 0 1.4rem; }
.page-head .eyebrow { color: var(--accent); font-size: 0.78rem; font-weight: 650; letter-spacing: 0.14em; text-transform: uppercase; }
.page-head h1 { font-size: clamp(2rem, 4vw, 2.8rem); letter-spacing: -0.035em; margin: 0.35rem 0; }
.page-head p { color: var(--muted); font-size: 1.02rem; max-width: 720px; margin: 0; line-height: 1.5; }
.stat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 1rem; margin: 1.2rem 0 1.4rem; }
.stat-card {
  background: rgba(255, 255, 255, 0.85); border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 20px; padding: 1.1rem 1.2rem; box-shadow: 0 8px 22px rgba(0, 0, 0, 0.035);
}
.stat-label { color: var(--subtle); font-size: 0.74rem; font-weight: 650; letter-spacing: 0.08em; text-transform: uppercase; }
.stat-value { font-size: 1.45rem; font-weight: 700; letter-spacing: -0.03em; margin-top: 0.3rem; }
.stat-sub { color: var(--muted); font-size: 0.82rem; margin-top: 0.15rem; word-break: break-word; }

/* Status pills and badges */
.status-row { display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 0.2rem 0 1rem; }
.status-pill {
  background: rgba(255, 255, 255, 0.78); border: 1px solid var(--border);
  border-radius: 999px; padding: 0.42rem 0.8rem; font-size: 0.82rem;
  font-weight: 550; color: #3a3a3c;
}
.status-pill .dot {
  display: inline-block; width: 0.45rem; height: 0.45rem; border-radius: 999px;
  background: #34c759; margin-right: 0.4rem; vertical-align: middle;
}
.status-pill .dot.amber { background: #ff9f0a; }
.doc-name { font-weight: 650; font-size: 1rem; letter-spacing: -0.01em; word-break: break-word; }
.doc-meta { color: var(--subtle); font-size: 0.82rem; margin-top: 0.15rem; word-break: break-word; }
.badge { display: inline-block; padding: 0.22rem 0.6rem; border-radius: 999px; font-size: 0.74rem; font-weight: 650; white-space: nowrap; }
.badge.ok { background: rgba(52, 199, 89, 0.12); color: #1a8f3a; }
.badge.warn { background: rgba(255, 159, 10, 0.14); color: #b26a00; }

/* Chat */
.mode-badge {
  display: inline-flex; align-items: center; gap: 0.4rem; font-size: 0.75rem;
  font-weight: 650; padding: 0.28rem 0.65rem; border-radius: 999px; margin-bottom: 0.45rem;
}
.mode-badge.grounded { background: rgba(0, 113, 227, 0.09); color: #0062c4; }
.mode-badge.general { background: rgba(255, 159, 10, 0.13); color: #a86300; }
.mode-badge.error { background: rgba(255, 59, 48, 0.1); color: #c4271e; }
.source-card {
  background: #f5f5f7; border: 1px solid rgba(0, 0, 0, 0.04);
  border-radius: 14px; padding: 0.8rem 0.95rem; margin-bottom: 0.6rem;
}
.source-head { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; margin-bottom: 0.35rem; }
.source-num {
  width: 1.35rem; height: 1.35rem; border-radius: 999px; background: var(--accent);
  color: #ffffff; font-size: 0.72rem; font-weight: 700;
  display: inline-flex; align-items: center; justify-content: center;
}
.source-doc { font-weight: 600; font-size: 0.86rem; }
.source-page, .source-score { color: var(--subtle); font-size: 0.76rem; }
.source-text { color: #3a3a3c; font-size: 0.84rem; line-height: 1.5; }

/* Empty state / footer */
.empty-card {
  text-align: center; background: rgba(255, 255, 255, 0.82);
  border: 1px dashed rgba(0, 0, 0, 0.14); border-radius: 24px;
  padding: 2.4rem 1.5rem; margin: 1.2rem 0;
}
.empty-card h3 { margin: 0 0 0.4rem; font-size: 1.2rem; }
.empty-card p { margin: 0 auto; color: var(--muted); max-width: 520px; line-height: 1.55; }
.app-footer { text-align: center; color: var(--subtle); font-size: 0.82rem; margin-top: 3rem; line-height: 1.6; }

/* Streamlit widget polish */
div[data-baseweb="input"], div[data-baseweb="base-input"] { border-radius: 12px; }
div[data-baseweb="select"] > div { border-radius: 12px; }
[data-testid="stFileUploaderDropzone"] {
  border-radius: 18px; border: 1.5px dashed rgba(0, 0, 0, 0.16);
  background: rgba(255, 255, 255, 0.65); padding: 1.4rem;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
  background: rgba(255, 255, 255, 0.84);
  border: 1px solid rgba(0, 0, 0, 0.06) !important;
  border-radius: 22px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.035);
}
[data-testid="stChatMessage"] {
  background: rgba(255, 255, 255, 0.86); border: 1px solid rgba(0, 0, 0, 0.06);
  border-radius: 20px; padding: 0.9rem 1.1rem; box-shadow: 0 6px 18px rgba(0, 0, 0, 0.03);
}
[data-testid="stChatInput"] { border-radius: 18px; }
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stExpander"] details {
  border-radius: 14px; background: rgba(255, 255, 255, 0.72); border: 1px solid rgba(0, 0, 0, 0.06);
}
.stTabs [data-baseweb="tab-list"] {
  gap: 0.35rem; background: rgba(0, 0, 0, 0.045); padding: 0.32rem; border-radius: 14px;
}
.stTabs [data-baseweb="tab"] { border-radius: 10px; padding: 0.5rem 0.95rem; font-weight: 600; height: auto; }
.stTabs [aria-selected="true"] { background: #ffffff; box-shadow: 0 1px 6px rgba(0, 0, 0, 0.08); }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }
div[role="dialog"] { border-radius: 24px; }

@media (max-width: 900px) {
  .flow-rail { grid-template-columns: 1fr; }
  .hero { padding-top: 2rem; }
}
"""

BRAND_HTML = """
<div class="brand">
  <svg width="28" height="28" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
    <defs>
      <linearGradient id="brand-gradient" x1="0" y1="0" x2="32" y2="32" gradientUnits="userSpaceOnUse">
        <stop stop-color="#0A84FF"/><stop offset="1" stop-color="#6E5BFF"/>
      </linearGradient>
    </defs>
    <rect width="32" height="32" rx="9" fill="url(#brand-gradient)"/>
    <path d="M9 12.5h14M9 16h9M9 19.5h11" stroke="white" stroke-width="2.2" stroke-linecap="round"/>
  </svg>
  <span>Hybrid RAG</span>
</div>
"""

HERO_HTML = """
<section class="hero">
  <div class="eyebrow">Hybrid search · Reranking · Grounded answers</div>
  <h1>Answers you can<br><span class="grad">trace to your documents.</span></h1>
  <p class="sub">Ask in plain language. Hybrid retrieval finds the right passages, a reranker keeps the best ones, and your chosen AI model answers with sources you can open.</p>
</section>
"""

PROVIDER_STRIP_HTML = """
<div class="provider-block">
  <div class="caption">Works with the providers you already use. One key is enough; mix and match for chat, embeddings and reranking.</div>
  <div class="provider-pills">
    <span class="provider-pill">OpenAI</span>
    <span class="provider-pill">Anthropic Claude</span>
    <span class="provider-pill">Google Gemini</span>
    <span class="provider-pill">OpenRouter</span>
    <span class="provider-pill">Groq</span>
    <span class="provider-pill">Mistral</span>
    <span class="provider-pill">DeepSeek</span>
    <span class="provider-pill">xAI</span>
    <span class="provider-pill">Together</span>
    <span class="provider-pill">Ollama</span>
    <span class="provider-pill">Cohere</span>
    <span class="provider-pill">Jina</span>
    <span class="provider-pill">Voyage</span>
    <span class="provider-pill">Custom URL</span>
  </div>
</div>
"""

FEATURES_HTML = """
<div class="feature-grid">
  <div class="feature-card">
    <div class="feature-icon">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
    </div>
    <h3>Hybrid retrieval</h3>
    <p>BM25 keyword search and vector similarity run together and are fused with Reciprocal Rank Fusion. Exact terms and meaning both count.</p>
  </div>
  <div class="feature-card">
    <div class="feature-icon">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 13 9 5 9-5"/></svg>
    </div>
    <h3>Reranked for precision</h3>
    <p>Cohere, Jina, Voyage, OpenRouter or the built-in reranker put the most useful passages first before the answer is written.</p>
  </div>
  <div class="feature-card">
    <div class="feature-icon">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="8" cy="15" r="4"/><path d="m11 12 8-8M15 4l5 5M17.5 6.5l2 2"/></svg>
    </div>
    <h3>No vendor lock-in</h3>
    <p>Use one key, for example OpenRouter, or mix OpenAI, Claude, Gemini, Groq, Mistral, DeepSeek, Together or local Ollama.</p>
  </div>
  <div class="feature-card">
    <div class="feature-icon">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/></svg>
    </div>
    <h3>Sources you can check</h3>
    <p>Every grounded answer shows the document and page it came from. General-knowledge answers are clearly labelled too.</p>
  </div>
</div>
"""

FLOW_SECTION_HTML = """
<div class="flow-panel">
  <div class="kicker">The pipeline</div>
  <h2>From PDF to a sourced answer.</h2>
  <p class="lead">Five simple steps. See exactly where your question goes and where the answer comes from.</p>
  <div class="flow-rail">
    <div class="flow-step">
      <div class="flow-num">1</div>
      <h4>Upload</h4>
      <p>Add one or more PDF documents to your workspace.</p>
    </div>
    <div class="flow-step">
      <div class="flow-num">2</div>
      <h4>Parse &amp; chunk</h4>
      <p>Text is extracted page by page and split into overlapping passages.</p>
    </div>
    <div class="flow-step">
      <div class="flow-num">3</div>
      <h4>Embed &amp; index</h4>
      <p>Each passage becomes a vector and searchable keywords.</p>
    </div>
    <div class="flow-step">
      <div class="flow-num">4</div>
      <h4>Retrieve &amp; rerank</h4>
      <p>Keyword and vector hits are fused, then a reranker reorders them.</p>
    </div>
    <div class="flow-step">
      <div class="flow-num">5</div>
      <h4>Answer</h4>
      <p>Your model answers from the best passages and cites their sources.</p>
    </div>
  </div>
</div>
"""

HOW_IT_WORKS_HTML = """
<div class="hiw-intro">
  <h3>From PDF to a grounded answer in five steps.</h3>
  <p>Here is the full flow — what happens to your document and your question, and how the answer is built.</p>
</div>
<div class="hiw-chain">
  <span class="hiw-chip">PDF upload</span><span class="hiw-arrow">→</span>
  <span class="hiw-chip">Parse &amp; chunk</span><span class="hiw-arrow">→</span>
  <span class="hiw-chip">Embed + BM25 index</span><span class="hiw-arrow">→</span>
  <span class="hiw-chip">Hybrid retrieval</span><span class="hiw-arrow">→</span>
  <span class="hiw-chip">Rerank</span><span class="hiw-arrow">→</span>
  <span class="hiw-chip">Grounded answer</span>
</div>
<div class="timeline">
  <div class="tl-item">
    <div class="tl-dot">1</div>
    <div class="tl-body">
      <h4>Add your documents</h4>
      <p>Upload PDFs on the Documents page. Text is extracted page by page. Password-protected or scanned PDFs with no selectable text are skipped with a clear message.</p>
    </div>
  </div>
  <div class="tl-item">
    <div class="tl-dot">2</div>
    <div class="tl-body">
      <h4>Chunk and embed</h4>
      <p>Each page is split into overlapping passages. Your embedding provider turns every passage into a vector, stored in SQLite or PostgreSQL alongside the document text.</p>
    </div>
  </div>
  <div class="tl-item">
    <div class="tl-dot">3</div>
    <div class="tl-body">
      <h4>Search two ways at once</h4>
      <p>Your question is embedded with the same model for semantic search, and matched by keywords with BM25. Both ranked lists are combined using Reciprocal Rank Fusion.</p>
    </div>
  </div>
  <div class="tl-item">
    <div class="tl-dot">4</div>
    <div class="tl-body">
      <h4>Rerank the candidates</h4>
      <p>A reranker scores the shortlisted passages against your question. Use Cohere, Jina, Voyage, OpenRouter or the built-in reranker. If an API reranker fails, the app falls back gracefully.</p>
    </div>
  </div>
  <div class="tl-item">
    <div class="tl-dot">5</div>
    <div class="tl-body">
      <h4>Answer with sources</h4>
      <p>The best passages become context for your chosen model. The answer cites [1], [2] and lists each source with its page. If nothing relevant is found, the app says so and can fall back to general knowledge — clearly labelled.</p>
    </div>
  </div>
</div>
<div class="tl-foot">Change providers any time in Settings. Pick a new embedding model and re-index your documents in one click on the Documents page.</div>
"""

FOOTER_HTML = """
<div class="app-footer">Hybrid Search RAG · Bring your own provider · Grounded answers always include their sources.</div>
"""
