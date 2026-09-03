import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './styles.css';

const API =
  import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

const demo = {
  name: 'Starter Circuit',
  description: '',
  board: {
    width_mm: 100,
    height_mm: 70,
    layers: 2,
  },
  components: [],
  connections: [],
  notes: [],
  warnings: [],
};

function App() {
  const [design, setDesign] = useState(demo);
  const [prompt, setPrompt] = useState(
    'Design a 3.3V ESP8266 Wi-Fi controller with DC input, decoupling capacitors, and an LED status indicator.'
  );

  const [width, setWidth] = useState(100);
  const [height, setHeight] = useState(70);
  const [layers, setLayers] = useState(2);

  const [useAI, setUseAI] = useState(true);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('Ready');

  const [selected, setSelected] = useState(null);
  const [tab, setTab] = useState('design');
  const [zoom, setZoom] = useState(1);
  const [health, setHealth] = useState(null);

  useEffect(() => {
    fetch(`${API}/api/health`)
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setHealth({ ok: false }));
  }, []);

  const issues = design.warnings || [];

  const selectedComponent = design.components.find(
    (c) => c.ref === selected
  );

  async function generate() {
    if (prompt.trim().length < 3) {
      setMessage('Please describe the circuit you want to build.');
      return;
    }

    setBusy(true);
    setMessage('Generating structured circuit...');

    try {
      const r = await fetch(`${API}/api/design/generate`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          prompt,
          board_width_mm: Number(width),
          board_height_mm: Number(height),
          layers: Number(layers),
          use_ai: useAI,
        }),
      });

      const data = await r.json();

      if (!r.ok) {
        throw new Error(data.detail || 'Generation failed');
      }

      setDesign(data.design);
      setSelected(null);

      setMessage(
        data.validation?.length
          ? `Generated with ${data.validation.length} review item(s).`
          : 'Design generated successfully.'
      );
    } catch (e) {
      setMessage(e?.message || 'Generation failed');
    } finally {
      setBusy(false);
    }
  }

  async function validate() {
    setBusy(true);
    setMessage('Running validation...');

    try {
      const r = await fetch(`${API}/api/design/validate`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ design }),
      });

      const d = await r.json();

      if (!r.ok) {
        throw new Error(d.detail || 'Validation failed');
      }

      setDesign((x) => ({
        ...x,
        warnings: d.issues || [],
      }));

      setMessage(
        d.valid
          ? 'No structural validation errors.'
          : 'Review validation warnings before fabrication.'
      );
    } catch (e) {
      setMessage(e?.message || 'Validation failed');
    } finally {
      setBusy(false);
    }
  }

  async function download(format) {
    try {
      const r = await fetch(`${API}/api/design/export`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          design,
          format,
        }),
      });

      if (!r.ok) {
        const text = await r.text();
        throw new Error(text || 'Export failed');
      }

      const blob = await r.blob();
      const url = URL.createObjectURL(blob);

      const a = document.createElement('a');
      a.href = url;
      a.download =
        (design.name || 'circuit').replace(/\s+/g, '_') +
        (format === 'json'
          ? '.json'
          : format === 'svg'
            ? '.svg'
            : '_BOM.csv');

      document.body.appendChild(a);
      a.click();
      a.remove();

      URL.revokeObjectURL(url);

      setMessage(`Exported ${format.toUpperCase()}.`);
    } catch (e) {
      setMessage(e?.message || 'Export failed');
    }
  }

  async function downloadPackage() {
    try {
      const r = await fetch(`${API}/api/design/export-package`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ design }),
      });

      if (!r.ok) {
        const text = await r.text();
        throw new Error(text || 'Project export failed');
      }

      const blob = await r.blob();
      const url = URL.createObjectURL(blob);

      const a = document.createElement('a');
      a.href = url;
      a.download =
        (design.name || 'circuit').replace(/\s+/g, '_') +
        '_project.zip';

      document.body.appendChild(a);
      a.click();
      a.remove();

      URL.revokeObjectURL(url);

      setMessage('Project package exported.');
    } catch (e) {
      setMessage(e?.message || 'Project export failed');
    }
  }

  function updateComponent(ref, patch) {
    setDesign((d) => ({
      ...d,
      components: d.components.map((c) =>
        c.ref === ref ? { ...c, ...patch } : c
      ),
    }));
  }

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <div className="logo">C</div>

          <div>
            <b>CircuitAI</b>
            <span>Studio</span>
          </div>
        </div>

        <div className="top-actions">
          <span
            className={`status ${
              health?.ok ? 'online' : 'offline'
            }`}
          >
            <i />
            {health?.ok
              ? 'Backend connected'
              : 'Backend offline'}
          </span>

          <button
            type="button"
            className="ghost"
            onClick={() => download('json')}
          >
            Save
          </button>

          <button
            type="button"
            className="primary"
            onClick={downloadPackage}
          >
            Export project
          </button>
        </div>
      </header>

      <main className="workspace">
        <aside className="left-panel">
          <div className="section-title">AI DESIGNER</div>

          <label htmlFor="design-prompt">
            Circuit requirements
          </label>

          <textarea
            id="design-prompt"
            name="design_prompt"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Describe the circuit you want..."
            autoComplete="off"
            rows={7}
          />

          <div className="row">
            <label htmlFor="use-ai-model">AI cloud model</label>

            <input
              id="use-ai-model"
              name="use_ai_model"
              type="checkbox"
              checked={useAI}
              onChange={(e) => setUseAI(e.target.checked)}
            />

            <span className="tiny">Gemini</span>
          </div>

          <button
            type="button"
            className="generate"
            disabled={busy}
            onClick={generate}
          >
            {busy ? 'Working...' : '✦ Generate circuit'}
          </button>

          <div className="section-title">BOARD</div>

          <div className="inputs">
            <label htmlFor="board-width">
              Width (mm)
              <input
                id="board-width"
                name="board_width_mm"
                type="number"
                min="10"
                max="2000"
                value={width}
                onChange={(e) => setWidth(e.target.value)}
              />
            </label>

            <label htmlFor="board-length">
              Length (mm)
              <input
                id="board-length"
                name="board_height_mm"
                type="number"
                min="10"
                max="2000"
                value={height}
                onChange={(e) => setHeight(e.target.value)}
              />
            </label>
          </div>

          <label htmlFor="board-layers">
            Layers
            <select
              id="board-layers"
              name="board_layers"
              value={layers}
              onChange={(e) => setLayers(e.target.value)}
            >
              <option value="1">1</option>
              <option value="2">2</option>
              <option value="4">4</option>
              <option value="6">6</option>
              <option value="8">8</option>
            </select>
          </label>

          <div className="hint">
            Any board size is accepted. The AI placement
            coordinates are constrained to the requested board
            dimensions.
          </div>

          <div className="section-title">TOOLS</div>

          <button
            type="button"
            className="tool"
            onClick={validate}
            disabled={busy}
          >
            ✓ Validate design
          </button>

          <button
            type="button"
            className="tool"
            onClick={() => download('svg')}
          >
            ⇩ Export schematic SVG
          </button>

          <button
            type="button"
            className="tool"
            onClick={() => download('bom')}
          >
            ▤ Export BOM CSV
          </button>

          <div className="section-title">STATUS</div>

          <div className="message">{message}</div>
        </aside>

        <section className="canvas-panel">
          <div className="canvas-toolbar">
            <div className="tabs">
              <button
                type="button"
                className={tab === 'design' ? 'active' : ''}
                onClick={() => setTab('design')}
              >
                Schematic
              </button>

              <button
                type="button"
                className={tab === 'board' ? 'active' : ''}
                onClick={() => setTab('board')}
              >
                PCB view
              </button>

              <button
                type="button"
                className={tab === 'bom' ? 'active' : ''}
                onClick={() => setTab('bom')}
              >
                BOM
              </button>
            </div>

            <div className="zoom">
              <button
                type="button"
                aria-label="Zoom out"
                onClick={() =>
                  setZoom((z) => Math.max(0.5, z - 0.1))
                }
              >
                −
              </button>

              <span>{Math.round(zoom * 100)}%</span>

              <button
                type="button"
                aria-label="Zoom in"
                onClick={() =>
                  setZoom((z) => Math.min(2, z + 0.1))
                }
              >
                +
              </button>
            </div>
          </div>

          {tab === 'bom' ? (
            <BOM design={design} />
          ) : (
            <CircuitCanvas
              design={design}
              boardMode={tab === 'board'}
              zoom={zoom}
              selected={selected}
              setSelected={setSelected}
            />
          )}

          <div className="canvas-footer">
            <span>{design.components.length} components</span>
            <span>{design.connections.length} connections</span>
            <span>
              {design.board.width_mm} × {design.board.height_mm} mm
            </span>
            <span>{design.board.layers}-layer</span>
          </div>
        </section>

        <aside className="right-panel">
          <div className="section-title">INSPECTOR</div>

          {selectedComponent ? (
            <>
              <h2>{selectedComponent.ref}</h2>

              <p className="muted">
                {selectedComponent.lib_id}
              </p>

              <label htmlFor="component-value">
                Value
                <input
                  id="component-value"
                  name="component_value"
                  value={selectedComponent.value || ''}
                  onChange={(e) =>
                    updateComponent(
                      selectedComponent.ref,
                      { value: e.target.value }
                    )
                  }
                />
              </label>

              <div className="inputs">
                <label htmlFor="component-x">
                  X mm
                  <input
                    id="component-x"
                    name="component_x_mm"
                    type="number"
                    value={selectedComponent.x ?? 0}
                    onChange={(e) =>
                      updateComponent(
                        selectedComponent.ref,
                        { x: Number(e.target.value) }
                      )
                    }
                  />
                </label>

                <label htmlFor="component-y">
                  Y mm
                  <input
                    id="component-y"
                    name="component_y_mm"
                    type="number"
                    value={selectedComponent.y ?? 0}
                    onChange={(e) =>
                      updateComponent(
                        selectedComponent.ref,
                        { y: Number(e.target.value) }
                      )
                    }
                  />
                </label>
              </div>

              <div className="section-title">PINS</div>

              {(selectedComponent.pins || []).map((p) => (
                <div className="pin" key={p.number}>
                  <b>{p.number}</b>
                  <span>{p.name}</span>
                  <small>{p.electrical_type}</small>
                </div>
              ))}
            </>
          ) : (
            <div className="empty">
              Select a component on the canvas to inspect and
              edit it.
            </div>
          )}

          <div className="section-title">REVIEW</div>

          {issues.length ? (
            <div className="warnings">
              {issues.map((x, i) => (
                <div className="warning" key={i}>
                  ⚠ {x}
                </div>
              ))}
            </div>
          ) : (
            <div className="safe">
              ✓ No current review warnings
            </div>
          )}

          <div className="disclaimer">
            AI-generated electronics require engineering review.
            Verify ratings, pinouts, footprints, isolation,
            creepage/clearance, thermal design, EMC and
            manufacturing rules before building.
          </div>
        </aside>
      </main>
    </div>
  );
}

function CircuitCanvas({
  design,
  boardMode,
  zoom,
  selected,
  setSelected,
}) {
  const W = 1200;
  const H = 760;
  const pad = 80;

  const scale =
    Math.min(
      (W - 2 * pad) / design.board.width_mm,
      (H - 2 * pad) / design.board.height_mm
    ) * zoom;

  const bw = design.board.width_mm * scale;
  const bh = design.board.height_mm * scale;

  const ox = (W - bw) / 2;
  const oy = (H - bh) / 2;

  const px = (x) => ox + x * scale;
  const py = (y) => oy + y * scale;

  const byref = Object.fromEntries(
    design.components.map((c) => [c.ref, c])
  );

  return (
    <div className="canvas-wrap">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="svg-canvas"
        onClick={() => setSelected(null)}
      >
        <defs>
          <pattern
            id="grid"
            width="20"
            height="20"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M20 0H0V20"
              fill="none"
              stroke="#253044"
              strokeWidth="1"
            />
          </pattern>
        </defs>

        <rect
          width="1200"
          height="760"
          fill="#0b1020"
        />

        <rect
          x={ox}
          y={oy}
          width={bw}
          height={bh}
          rx="12"
          fill={
            boardMode ? '#102718' : 'url(#grid)'
          }
          stroke="#4f6b7a"
          strokeWidth="3"
        />

        {boardMode && (
          <rect
            x={ox}
            y={oy}
            width={bw}
            height={bh}
            rx="12"
            fill="url(#grid)"
            opacity=".3"
          />
        )}

        {design.connections.map((n, i) => {
          const a = byref[n.from_ref];
          const b = byref[n.to_ref];

          if (!a || !b) return null;

          const x1 = px(a.x);
          const y1 = py(a.y);
          const x2 = px(b.x);
          const y2 = py(b.y);

          const mx = (x1 + x2) / 2;

          return (
            <g key={i}>
              <path
                d={`M${x1} ${y1} H${mx} V${y2} H${x2}`}
                fill="none"
                stroke={
                  boardMode ? '#d29922' : '#e6b450'
                }
                strokeWidth={
                  boardMode ? 4 : 2.5
                }
              />

              <circle
                cx={x1}
                cy={y1}
                r="4"
                fill="#e6b450"
              />

              <circle
                cx={x2}
                cy={y2}
                r="4"
                fill="#e6b450"
              />
            </g>
          );
        })}

        {design.components.map((c) => (
          <g
            key={c.ref}
            transform={`translate(${px(c.x)} ${py(
              c.y
            )}) rotate(${c.rotation || 0})`}
            onClick={(e) => {
              e.stopPropagation();
              setSelected(c.ref);
            }}
            className="component"
          >
            <rect
              x="-58"
              y="-30"
              width="116"
              height="60"
              rx="8"
              fill={
                selected === c.ref
                  ? '#173b5e'
                  : '#111827'
              }
              stroke={
                selected === c.ref
                  ? '#58a6ff'
                  : '#526173'
              }
              strokeWidth={
                selected === c.ref ? 3 : 2
              }
            />

            <text
              y="-5"
              textAnchor="middle"
              fill="#f0f6fc"
              fontSize="16"
              fontWeight="700"
            >
              {c.ref}
            </text>

            <text
              y="15"
              textAnchor="middle"
              fill="#9da7b5"
              fontSize="12"
            >
              {(c.value || '').slice(0, 20)}
            </text>
          </g>
        ))}

        <text
          x="30"
          y="35"
          fill="#f0f6fc"
          fontSize="22"
          fontWeight="700"
        >
          {design.name}
        </text>

        <text
          x="30"
          y="58"
          fill="#8b949e"
          fontSize="14"
        >
          {design.board.width_mm} × {design.board.height_mm} mm ·{' '}
          {design.board.layers} layers
        </text>
      </svg>
    </div>
  );
}

function BOM({ design }) {
  return (
    <div className="bom">
      <table>
        <thead>
          <tr>
            <th>Ref</th>
            <th>Value</th>
            <th>Footprint</th>
            <th>Library</th>
          </tr>
        </thead>

        <tbody>
          {design.components.map((c) => (
            <tr key={c.ref}>
              <td>
                <b>{c.ref}</b>
              </td>

              <td>{c.value}</td>

              <td>{c.footprint || '—'}</td>

              <td>{c.lib_id}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);