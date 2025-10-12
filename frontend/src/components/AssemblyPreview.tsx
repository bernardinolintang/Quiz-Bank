import React, { useEffect, useRef, useState, useLayoutEffect } from "react";
import axios from "../api/client";

export default function AssemblyPreview({ items }: { items: any[] }) {
  const [fullItems, setFullItems] = useState<any[]>(items || []);
  const [similarMap, setSimilarMap] = useState<Record<string, boolean>>({});
  const [pairs, setPairs] = useState<Array<{ id_a: string; id_b: string; score: number }>>([]);
  const [showPairs, setShowPairs] = useState(false);

  // refs for item elements and container
  const containerRef = useRef<HTMLDivElement | null>(null);
  const refs = useRef<Map<string, HTMLDivElement | null>>(new Map());

  // lines to draw (computed from pairs + element positions)
  const [lines, setLines] = useState<Array<{ x1: number; y1: number; x2: number; y2: number }>>([]);

  useEffect(() => {
    setFullItems(items || []);
    const ids = (items || []).map((i) => i.id).filter(Boolean);
    if (ids.length > 1) {
      fetch("/questions/similarity", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ids, threshold: 70 }),
      })
        .then((r) => r.json())
        .then((res) => {
          const map: Record<string, boolean> = {};
          const pairList = (res.pairs || []).map((p: any) => ({
            id_a: p.id_a,
            id_b: p.id_b,
            score: p.score || p.score,
          }));
          pairList.forEach((p: any) => {
            map[p.id_a] = true;
            map[p.id_b] = true;
          });
          setSimilarMap(map);
          setPairs(pairList);
        })
        .catch(() => {
          setSimilarMap({});
          setPairs([]);
        });
    } else {
      setSimilarMap({});
      setPairs([]);
    }
  }, [items]);

  // compute svg lines whenever pairs, items, showPairs or window resizes
  useLayoutEffect(() => {
    function computeLines() {
      const c = containerRef.current;
      if (!c || !showPairs || pairs.length === 0) {
        setLines([]);
        return;
      }
      const crect = c.getBoundingClientRect();
      const newLines: Array<{ x1: number; y1: number; x2: number; y2: number }> = [];
      pairs.forEach((p) => {
        const a = refs.current.get(p.id_a);
        const b = refs.current.get(p.id_b);
        if (!a || !b) return;
        const ra = a.getBoundingClientRect();
        const rb = b.getBoundingClientRect();
        // find center points relative to container
        const x1 = ra.left + ra.width / 2 - crect.left;
        const y1 = ra.top + ra.height / 2 - crect.top;
        const x2 = rb.left + rb.width / 2 - crect.left;
        const y2 = rb.top + rb.height / 2 - crect.top;
        newLines.push({ x1, y1, x2, y2 });
      });
      setLines(newLines);
    }

    computeLines();
    const ro = new ResizeObserver(() => computeLines());
    if (containerRef.current) ro.observe(containerRef.current);
    window.addEventListener("scroll", computeLines, true);
    window.addEventListener("resize", computeLines);
    return () => {
      ro.disconnect();
      window.removeEventListener("scroll", computeLines, true);
      window.removeEventListener("resize", computeLines);
    };
  }, [pairs, showPairs, fullItems]);

  return (
    <div style={{ position: "relative", padding: 8 }} ref={containerRef}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ fontWeight: 700 }}>Assembly Preview ({fullItems.length})</div>
        <div>
          <button
            onClick={() => setShowPairs((s) => !s)}
            style={{
              marginLeft: 8,
              padding: "6px 10px",
              borderRadius: 4,
              border: "1px solid #ccc",
              background: showPairs ? "#1f6feb" : "#fff",
              color: showPairs ? "#fff" : "#000",
            }}
            title="Toggle similar-pairs overlay"
          >
            {showPairs ? "Hide similar pairs" : "Show similar pairs"}
          </button>
        </div>
      </div>

      <div style={{ position: "relative" }}>
        {/* svg overlay for lines */}
        {showPairs && lines.length > 0 && (
          <svg
            style={{ position: "absolute", left: 0, top: 0, pointerEvents: "none", width: "100%", height: "100%", zIndex: 1 }}
          >
            {lines.map((ln, idx) => (
              <g key={idx}>
                <line
                  x1={ln.x1}
                  y1={ln.y1}
                  x2={ln.x2}
                  y2={ln.y2}
                  stroke="#f59"
                  strokeWidth={2}
                  strokeOpacity={0.9}
                />
                {/* small circles on ends */}
                <circle cx={ln.x1} cy={ln.y1} r={4} fill="#f59" />
                <circle cx={ln.x2} cy={ln.y2} r={4} fill="#f59" />
              </g>
            ))}
          </svg>
        )}

        <div style={{ position: "relative", zIndex: 2 }}>
          {(fullItems || []).map((it) => (
            <div
              key={it.id}
              ref={(el) => refs.current.set(it.id, el)}
              style={{
                padding: 8,
                borderBottom: "1px solid #eee",
                background: similarMap[it.id] ? "#fff7f6" : "#fff",
                display: "flex",
                flexDirection: "column",
                gap: 6,
                position: "relative",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div style={{ fontWeight: 600 }}>{it.title || it.id}</div>
                {similarMap[it.id] ? (
                  <span style={{ background: "#f59", color: "#fff", padding: "2px 6px", borderRadius: 4, fontSize: 12 }}>
                    Similar
                  </span>
                ) : null}
              </div>
              <div style={{ color: "#666", fontSize: 13, marginTop: 6 }}>{(it.preview || it.content || "").slice(0, 200)}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
