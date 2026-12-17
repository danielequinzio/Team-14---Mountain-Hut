import React, { useState } from "react"; // React is needed: the JSX compiles to React.createElement
import { formatDuration, formatMoment, minutesToStart, returnStatus } from "../staff/hikeUtils";
import "./HikeCard.css";

/*
  hike: {
    id,
    hiker: { name, username },
    destination,                      // "Lago Nero"
    route: ["Sauze d'Oulx", "Sportinia", "Lago Nero"],
    departure_time,                   // ISO
    expected_return,                  // ISO
    status?,                          // "starting" | "in_progress" | "overdue" (computed if missing)
    party_size?,                      // people in the party, null when the hiker did not say
    participants?: [{ id, name, phone? }], // the people hiking with the hiker
    emergency_contact?,               // who to call for the hiker, null when not available
  }
  now: the page's clock in ms, so every card and the page agree on who is late
  canSeeDetails: only the warden can open the card to see the emergency contact and the party
*/
export default function HikeCard({ hike, now, canSeeDetails = false }) {
  const [open, setOpen] = useState(false);

  const status = hike.status ?? computeStatus(hike, now);
  const badge = badgeFor(hike, status, now);
  const participants = hike.participants ?? [];
  const hasParticipants = participants.length > 0;
  const panelId = `hike-${hike.id}-details`;

  const toggle = () => canSeeDetails && setOpen((o) => !o);

  return (
    <article className={`hc${open ? " is-open" : ""}`} data-status={status}>
      <button
        type="button"
        className="hc__top"
        onClick={toggle}
        aria-expanded={canSeeDetails ? open : undefined}
        aria-controls={canSeeDetails ? panelId : undefined}
        disabled={!canSeeDetails}
      >
        <span className="hc__badge">
          <span className="hc__badge-value">{badge.value}</span>
          <span className="hc__badge-label">{badge.label}</span>
        </span>

        <span className="hc__col">
          <span className="hc__title">{hike.hiker.name}</span>
          <span className="hc__muted">Party size: {partySizeText(hike.party_size, participants.length)}</span>
        </span>

        <span className="hc__col">
          <span className="hc__title">{hike.destination}</span>
          <span className="hc__route">
            {hike.route.map((stop, i) => (
              <span key={i} className="hc__stop">
                {i > 0 && <span className="hc__arrow" aria-hidden="true">→</span>}
                {stop}
              </span>
            ))}
          </span>
        </span>

        <span className="hc__times">
          <span>
            {status === "starting" ? "Leaves" : "Left"}{" "}
            <strong>{formatMoment(hike.departure_time, now)}</strong>
          </span>
          <span>
            Due <strong className="hc__due">{formatMoment(hike.expected_return, now)}</strong>
          </span>
        </span>

        <span className="hc__chev" aria-hidden="true">
          {canSeeDetails && (
            <svg viewBox="0 0 16 16" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M3 5.5l5 5 5-5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          )}
        </span>
      </button>

      {/* always in the page, so it can slide both ways; inert while closed: the keyboard and
          the screen readers skip it */}
      {canSeeDetails && (
        <div id={panelId} className="hc__panel" inert={!open}>
          <div className="hc__clip">
            <div className="hc__participants">
              <div className="hc__emergency">
                <span className="hc__section-label">Emergency contact</span>
                {hike.emergency_contact ? (
                  <span className="hc__phone">{hike.emergency_contact}</span>
                ) : (
                  <span className="hc__muted">Not available</span>
                )}
              </div>

              {hasParticipants ? (
                <>
                  <div className="hc__p-row hc__p-head">
                    <span>Participant</span>
                    <span>Phone</span>
                  </div>
                  {participants.map((p) => (
                    <div key={p.id ?? p.name} className="hc__p-row">
                      <span>{p.name}</span>
                      <span className="hc__phone">{p.phone ?? "—"}</span>
                    </div>
                  ))}
                </>
              ) : (
                <p className="hc__muted hc__no-party">No other participants listed.</p>
              )}
            </div>
          </div>
        </div>
      )}
    </article>
  );
}

/* ---------- helpers ---------- */

function computeStatus(h, now) {
  if (minutesToStart(h.departure_time, now) > 0) return "starting";
  return returnStatus(h.expected_return, now).late ? "overdue" : "in_progress";
}

function badgeFor(h, status, now) {
  if (status === "starting") {
    const minutes = minutesToStart(h.departure_time, now);
    return minutes <= 0
      ? { value: "Now", label: "starting" }
      : { value: formatDuration(minutes), label: "to start" };
  }
  const { minutes } = returnStatus(h.expected_return, now);
  if (status === "overdue") return { value: formatDuration(minutes), label: "overdue" };
  return minutes === 0
    ? { value: "Now", label: "due back" }
    : { value: formatDuration(minutes), label: "to return" };
}

// The size the hiker declared. Without it, the people listed and the hiker are the minimum;
// with no information at all the card says so, it must not look like a person alone.
function partySizeText(partySize, listed) {
  if (partySize != null) return partySize;
  return listed > 0 ? `at least ${listed + 1}` : "not specified";
}
