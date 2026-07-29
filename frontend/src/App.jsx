import React, { useState, useEffect } from 'react';

// Example Tickets
const EXAMPLE_TICKETS = [
  {
    label: "Loan Approval",
    text: "mera loan abhi tak approve nahi hua, application submit kiye 15 din ho gaye. urgent chahiye reply."
  },
  {
    label: "Card Blocked",
    text: "card block ho gaya hai, urgent help chahiye asap"
  },
  {
    label: "Signature Update",
    text: "mera signature update karna hai bank records mein"
  },
  {
    label: "Failed EMI",
    text: "EMI payment fail ho gaya par account se balance kat gaya, help!"
  }
];

export default function App() {
  const [inputText, setInputText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const [backendAvailable, setBackendAvailable] = useState(true);

  // Check backend health on mount
  useEffect(() => {
    checkHealth();
  }, []);

  const checkHealth = async () => {
    try {
      const res = await fetch("http://localhost:8000/health");
      if (res.ok) {
        setBackendAvailable(true);
      } else {
        setBackendAvailable(false);
      }
    } catch (err) {
      setBackendAvailable(false);
    }
  };

  const handleAnalyze = async (e, textToSubmit = null) => {
    if (e) e.preventDefault();
    
    const targetText = textToSubmit !== null ? textToSubmit : inputText;
    if (!targetText.trim()) return;

    setLoading(true);
    setError(null);
    setResult(null);

    // Re-verify health quickly
    await checkHealth();

    try {
      const res = await fetch("http://localhost:8000/process", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({ text: targetText })
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Server returned status ${res.status}`);
      }

      const data = await res.json();
      setResult(data);
    } catch (err) {
      setError(err.message || "Failed to connect to the backend server.");
    } finally {
      setLoading(false);
    }
  };

  const handleExampleClick = (text) => {
    setInputText(text);
    handleAnalyze(null, text);
  };

  return (
    <div className="app-container">
      {/* Calm, persistent health banner */}
      {!backendAvailable && (
        <div className="health-banner">
          Backend not running — start the FastAPI server first
        </div>
      )}

      <header className="app-header">
        <h1>Support Ticket Router</h1>
        <p className="app-subtitle">
          Real-time multilingual (Hindi-English) classification, extraction, and routing
        </p>
      </header>

      <main className="app-grid">
        {/* LEFT COLUMN: Input & Extraction */}
        <section className="column left-column">
          <div className="card-flat">
            <h2>Raw Support Ticket</h2>
            <form onSubmit={handleAnalyze}>
              <textarea
                placeholder="Enter Hinglish ticket here (e.g., 'mera loan status update chahiye...')"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                disabled={loading}
              />
              <button 
                type="submit" 
                className="btn-primary" 
                disabled={loading || !inputText.trim()}
              >
                {loading ? "Analyzing Ticket..." : "Analyze Ticket"}
              </button>
            </form>

            <div className="examples-section">
              <span className="section-label">Try an example:</span>
              <div className="examples-chips">
                {EXAMPLE_TICKETS.map((ex, idx) => (
                  <button
                    key={idx}
                    type="button"
                    className="chip-btn"
                    onClick={() => handleExampleClick(ex.text)}
                    disabled={loading}
                  >
                    {ex.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {result && (
            <>
              {/* Language Breakdown */}
              <div className="card-flat">
                <h2>Language Breakdown</h2>
                <p className="field-desc">Identified words tagged as Hindi (HI) or English (EN).</p>
                <LanguageTags languageTags={result.language_tags} />
              </div>

              {/* Extracted Entities */}
              <div className="card-flat">
                <h2>Extracted Entities</h2>
                <p className="field-desc">Extracted parameters grouped by context type.</p>
                <EntityChips entities={result.entities} />
              </div>
            </>
          )}
        </section>

        {/* RIGHT COLUMN: Router Panel */}
        <section className="column right-column">
          {loading && (
            <div className="loading-state">
              <div className="spinner"></div>
              <p>Routing and classifying ticket...</p>
            </div>
          )}

          {error && (
            <div className="error-state">
              <h3>Analysis Failed</h3>
              <p>{error}</p>
              <button className="btn-secondary" onClick={(e) => handleAnalyze(e)}>
                Retry Analysis
              </button>
            </div>
          )}

          {!loading && !error && !result && (
            <div className="empty-state">
              <p>Submit a Hinglish ticket to view intent classification and routing decisions.</p>
            </div>
          )}

          {result && !loading && !error && (
            <div className="router-panel">
              <div className="card-flat primary-focus">
                <h2>Decision Panel</h2>

                {/* Predicted Intent */}
                <div className="metrics-group">
                  <span className="metrics-label">Predicted Intent</span>
                  <ConfidenceBar
                    confidence={result.intent.confidence}
                    margin={result.intent.margin}
                    predicted={result.intent.predicted}
                    type="intent"
                  />
                </div>

                {/* Predicted Urgency */}
                <div className="metrics-group">
                  <span className="metrics-label">Predicted Urgency</span>
                  <ConfidenceBar
                    confidence={result.urgency.confidence}
                    predicted={result.urgency.predicted}
                    type="urgency"
                  />
                </div>

                {/* Routing Decision */}
                <div className="metrics-group">
                  <span className="metrics-label">Routing Decision</span>
                  <RoutingCard 
                    routing={result.routing} 
                    margin={result.intent.margin} 
                  />
                </div>

                {/* Auto-generated why explanation */}
                <div className="explanation-section">
                  <p className="why-text">{buildExplanation(result)}</p>
                </div>
              </div>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

// SUB-COMPONENTS

// 1. Language Tags
function LanguageTags({ languageTags }) {
  if (!languageTags || languageTags.length === 0) {
    return <p className="empty-text">No words analyzed.</p>;
  }
  return (
    <div className="language-tags">
      {languageTags.map(([word, tag], idx) => {
        let tagClass = "tag-unk";
        if (tag === "HI") tagClass = "tag-hi";
        if (tag === "EN") tagClass = "tag-en";
        return (
          <span key={idx} className={`lang-word-tag ${tagClass}`}>
            <span className="word">{word}</span>
            <span className="tag-indicator">{tag}</span>
          </span>
        );
      })}
    </div>
  );
}

// 2. Entity Chips
function EntityChips({ entities }) {
  const entityTypes = ["PRODUCT", "AMOUNT", "DURATION", "ISSUE_TYPE"];
  const hasEntities = entities && Object.keys(entities).some(key => entities[key] && entities[key].length > 0);

  if (!hasEntities) {
    return <p className="empty-text">No entities extracted.</p>;
  }

  return (
    <div className="entities-list">
      {entityTypes.map((type) => {
        const values = entities[type] || [];
        if (values.length === 0) return null;
        
        let colorClass = "ent-default";
        if (type === "PRODUCT") colorClass = "ent-product";
        if (type === "AMOUNT") colorClass = "ent-amount";
        if (type === "DURATION") colorClass = "ent-duration";
        if (type === "ISSUE_TYPE") colorClass = "ent-issue";

        return (
          <div key={type} className="entity-row">
            <span className="entity-type">{type}</span>
            <div className="entity-pills">
              {values.map((val, idx) => (
                <span key={idx} className={`entity-pill ${colorClass}`}>
                  {val}
                </span>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// 3. Confidence Bar
function ConfidenceBar({ confidence, margin, predicted, type }) {
  const pct = Math.min(100, Math.max(0, Math.round(confidence * 100)));
  
  // Decide fill color
  let fillColor = "var(--accent-color)"; // Indigo default
  if (type === "urgency") {
    const val = predicted.toLowerCase();
    if (val === "low") fillColor = "#8b949e";      // Gray
    if (val === "medium") fillColor = "#d97706";   // Amber
    if (val === "high" || val === "urgent") fillColor = "#dc2626"; // Red
  }

  // Formatting predicted name (e.g. loan_status_delay -> Loan Status Delay)
  const formatName = (str) => {
    if (!str) return "";
    return str.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ');
  };

  return (
    <div className="bar-container">
      <div className="bar-labels">
        <span className="predicted-name">{formatName(predicted)}</span>
        <span className="percentage-value">{pct}% confidence</span>
      </div>
      <div className="bar-track">
        <div className="bar-fill" style={{ width: `${pct}%`, backgroundColor: fillColor }} />
      </div>
      {margin !== undefined && (
        <span className="bar-secondary-info">Confidence Margin: {margin.toFixed(2)}</span>
      )}
    </div>
  );
}

// 4. Routing Card
function RoutingCard({ routing, margin }) {
  if (!routing) return null;
  const { status, department, suggested_department } = routing;

  if (status === "routed") {
    return (
      <div className="routing-result-card routed">
        <div className="card-badge badge-routed">Routed</div>
        <div className="card-text">
          <span className="routing-label">Routed to:</span>
          <span className="routing-value">{department}</span>
        </div>
      </div>
    );
  }

  if (status === "needs_human_review") {
    return (
      <div className="routing-result-card review">
        <div className="card-badge badge-review">Needs Human Review</div>
        <div className="card-text">
          <span className="routing-label">Suggested department:</span>
          <span className="routing-value">{suggested_department || "General Support"}</span>
        </div>
        <div className="card-explanation">
          Low confidence margin ({margin?.toFixed(2)}) — flagged for manual routing
        </div>
      </div>
    );
  }

  return null;
}

// Helper to auto-generate the one-line explanation
const buildExplanation = (response) => {
  if (!response) return "";
  const { routing, intent, entities } = response;
  
  const targetDept = routing.status === "routed" 
    ? routing.department 
    : (routing.suggested_department || "General Support");

  const cleanIntent = intent?.predicted 
    ? intent.predicted.replace(/_/g, ' ') 
    : "";

  const entityVals = [];
  if (entities) {
    Object.values(entities).forEach(list => {
      if (Array.isArray(list)) {
        list.forEach(v => {
          if (v && !entityVals.includes(v)) {
            entityVals.push(v);
          }
        });
      }
    });
  }

  const listItems = [cleanIntent, ...entityVals].filter(Boolean).join(", ");
  
  return `Routed to ${targetDept} — ticket mentions ${listItems || "general queries"}`;
};
