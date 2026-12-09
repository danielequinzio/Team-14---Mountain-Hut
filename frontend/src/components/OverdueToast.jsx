import React, { useEffect, useMemo, useState } from "react";
import "./OverdueToast.css";

// alerts: [{ id, hiker_name, hike_name, expected_arrival }]  (expected_arrival = ISO string)
// onAcknowledge(id): called on "Got it" (e.g. PATCH /alerts/:id/ack)
// onDetails(alert):  called on "Details" (e.g. navigate(`/hikes/${alert.hike_id}`))
// leaving: true while the popup plays its exit animation, just before it is removed


export default function OverdueToast({ alerts, onAcknowledge, onDetails, leaving = false }) {
  const [index, setIndex] = useState(0);
  const [now, setNow] = useState(() => Date.now());

  // refresh "missing for" every 30s
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 30_000);
    return () => clearInterval(t);
  }, []);

  // most overdue first
  const list = useMemo(
    () =>
      alerts
        .map((a) => ({
          ...a,
          missingMin: Math.max(0, Math.floor((now - new Date(a.expected_arrival)) / 60_000)),
        }))
        .sort((a, b) => b.missingMin - a.missingMin),
    [alerts, now]
  );

  // keep index valid when alerts are removed
  useEffect(() => {
    if (index >= list.length) setIndex(0);
  }, [list.length, index]);

  if (list.length === 0) return null;

  const current = list[Math.min(index, list.length - 1)];
  const severity = current.missingMin >= 240 ? "danger" : "warning";
  const multi = list.length > 1;

  const prev = () => setIndex((i) => (i - 1 + list.length) % list.length);
  const next = () => setIndex((i) => (i + 1) % list.length);

  return (
    <div
      className={`ot ot--${severity}${leaving ? " ot--leaving" : ""}`}
      role="alert"
      aria-live="assertive"
      inert={leaving}
    >
      <div className="ot__head">
        <span className="ot__icon" aria-hidden="true">⚠</span>
        <span className="ot__label">HIKER OVERDUE</span>
        {multi && <span className="ot__count">{index + 1}/{list.length}</span>}
      </div>

      {/* the key remounts the rows on every switch, so the new alert fades in */}
      <dl className="ot__rows ot__swap" key={current.id}>
        <Row label="Hiker" value={current.hiker_name} />
        <Row label="Hike" value={current.hike_name} />
        <Row label="Expected" value={formatTime(current.expected_arrival)} />
        <Row label="Missing for" value={formatMissing(current.missingMin)} accent />
      </dl>

      <div className="ot__foot">
        <div className="ot__pager">
          {multi && (
            <>
              <button className="ot__arrow" onClick={prev} aria-label="Previous alert">‹</button>
              {list.map((a, i) => (
                <button
                  key={a.id}
                  className={`ot__dot ot__dot--${a.missingMin >= 240 ? "danger" : "warning"} ${i === index ? "is-active" : ""}`}
                  onClick={() => setIndex(i)}
                  aria-label={`Alert ${i + 1}`}
                  aria-current={i === index}
                />
              ))}
              <button className="ot__arrow" onClick={next} aria-label="Next alert">›</button>
            </>
          )}
        </div>
        <div className="ot__actions">
          <button className="ot__btn ot__btn--ghost" onClick={() => onAcknowledge(current.id)}>
            Got it
          </button>
          <button className="ot__btn ot__btn--amber" onClick={() => onDetails(current)}>
            Details
          </button>
        </div>
      </div>
    </div>
  );
}

function Row({ label, value, accent }) {
  return (
    <div className="ot__row">
      <dt>{label}</dt>
      <dd className={accent ? "ot__accent" : undefined}>{value}</dd>
    </div>
  );
}

function formatTime(iso) {
  return new Date(iso).toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
}

function formatMissing(min) {
  if (min < 60) return `${min}m`;
  return `${Math.floor(min / 60)}h ${min % 60}m`;
}
