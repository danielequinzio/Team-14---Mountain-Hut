import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import NavBar from "../components/NavBar";
import { copyWeekSchedule, listWeekSlots } from "../staff/slotsApi";
import {
  addDays,
  formatShortDay,
  formatTimeRange,
  formatWeekRange,
  hutDay,
  isValidDay,
  todayInHut,
  weekStart,
} from "../staff/slotUtils";
import "../auth/auth.css";
import "../staff/staff.css";
import "./RepeatSchedule.css";

const MAX_WEEKS = 12;

// Staff page (employee and warden): copies the slots of one week onto one or
// more later weeks, so the schedule does not have to be defined slot by slot.
// The backend replaces the slots of the target weeks and refuses the copy when
// one of them already has bookings.
export default function RepeatSchedule() {
  const today = todayInHut();
  const [sourceDay, setSourceDay] = useState(today);
  // by default: the week after next, the first one that is surely a valid target
  const [targetDay, setTargetDay] = useState(addDays(weekStart(today), 14));
  const [weeksText, setWeeksText] = useState("1");
  const [confirming, setConfirming] = useState(false);
  const [result, setResult] = useState({ status: "idle" }); // idle | saving | done | error
  const [refreshKey, setRefreshKey] = useState(0);
  const confirmRef = useRef(null);

  useEffect(() => {
    document.title = "Repeat schedule · Mountain Hut";
  }, []);

  useEffect(() => {
    if (confirming) confirmRef.current?.focus();
  }, [confirming]);

  const sourceStart = isValidDay(sourceDay) ? weekStart(sourceDay) : null;
  const targetStart = isValidDay(targetDay) ? weekStart(targetDay) : null;
  const weeks = Number(weeksText);
  const source = useWeekSlots(sourceStart, refreshKey);
  const target = useWeekSlots(targetStart, refreshKey);

  const problems = findProblems({ sourceStart, targetStart, weeks, today });
  const sourceReady = source.status === "ready" && source.slots.length > 0;
  const canCopy = problems.length === 0 && sourceReady && result.status !== "saving";

  // any change of the choices closes the confirmation and clears the last result
  function editField(setter, value) {
    setter(value);
    setConfirming(false);
    setResult({ status: "idle" });
  }

  function handleCopy() {
    setResult({ status: "saving" });
    copyWeekSchedule({
      sourceWeek: sourceStart,
      targetWeek: targetStart,
      numberOfWeeks: weeks,
    })
      .then((created) => {
        setResult({ status: "done", created: created.length, weeks });
        setRefreshKey((key) => key + 1); // reload the previews: the target weeks changed
      })
      .catch((caught) => {
        setResult({ status: "error", ...explainCopyError(caught) });
      })
      .finally(() => {
        setConfirming(false);
      });
  }

  return (
    <div className="au-page">
      <NavBar />

      <main className="st-main">
        <header className="st-header">
          <div>
            <span className="au-eyebrow">Staff</span>
            <h1>Repeat schedule</h1>
            <p className="st-lead">
              Copy the slots of one week onto one or more later weeks, so you do not have to
              define them one by one. You can still change each slot afterwards.
            </p>
          </div>
          <Link to="/staff/slots" className="au-btn au-btn--ghost">
            Back to slots
          </Link>
        </header>

        <div className="rs-grid">
          <section className="rs-card" aria-labelledby="rs-source-title">
            <h2 id="rs-source-title">1. Week to copy</h2>
            <div className="rs-field">
              <label htmlFor="rs-source-date">Any day of the source week</label>
              <input
                id="rs-source-date"
                type="date"
                value={sourceDay}
                onChange={(event) => editField(setSourceDay, event.target.value)}
              />
              {sourceStart && <p className="rs-range">{formatWeekRange(sourceStart)}</p>}
            </div>
            <WeekPreview start={sourceStart} state={source} />
          </section>

          <section className="rs-card" aria-labelledby="rs-target-title">
            <h2 id="rs-target-title">2. Where to copy it</h2>
            <div className="rs-field">
              <label htmlFor="rs-target-date">Any day of the first target week</label>
              <input
                id="rs-target-date"
                type="date"
                value={targetDay}
                onChange={(event) => editField(setTargetDay, event.target.value)}
              />
            </div>
            <div className="rs-field">
              <label htmlFor="rs-weeks">Number of weeks (1 to {MAX_WEEKS})</label>
              <input
                id="rs-weeks"
                type="number"
                inputMode="numeric"
                min="1"
                max={MAX_WEEKS}
                value={weeksText}
                onChange={(event) => editField(setWeeksText, event.target.value)}
              />
            </div>
            {targetStart && Number.isInteger(weeks) && weeks > 0 && (
              <p className="rs-range">{formatWeekRange(targetStart, weeks)}</p>
            )}
            <TargetNote state={target} />
          </section>
        </div>

        {problems.length > 0 && (
          <ul className="rs-problems" aria-label="What to fix before copying">
            {problems.map((problem) => (
              <li key={problem}>{problem}</li>
            ))}
          </ul>
        )}

        {result.status === "done" && (
          <div className="rs-banner rs-banner--success" role="status">
            <p>
              <strong>Done.</strong> {result.created} {plural(result.created, "slot")} created
              across {result.weeks} {plural(result.weeks, "week")}.
            </p>
            <Link to="/staff/slots">See the slots</Link>
          </div>
        )}

        {result.status === "error" && (
          <div className="rs-banner rs-banner--error" role="alert">
            <p>{result.message}</p>
            {result.expired && (
              <Link to="/login" state={{ from: "/staff/repeat-schedule" }}>
                Log in again
              </Link>
            )}
          </div>
        )}

        {confirming ? (
          <section className="rs-confirm" aria-labelledby="rs-confirm-title">
            <h2 id="rs-confirm-title" ref={confirmRef} tabIndex={-1}>
              Replace the target weeks?
            </h2>
            <p>
              This copies {source.slots.length} {plural(source.slots.length, "slot")} from{" "}
              {formatWeekRange(sourceStart)} onto {formatWeekRange(targetStart, weeks)}. Slots
              already in the target {plural(weeks, "week")} will be replaced. This works only if
              none of them has bookings.
            </p>
            <div className="rs-actions">
              <button
                type="button"
                className="au-btn au-btn--primary"
                onClick={handleCopy}
                disabled={result.status === "saving"}
              >
                {result.status === "saving" ? "Copying…" : "Yes, copy the schedule"}
              </button>
              <button
                type="button"
                className="au-btn au-btn--ghost"
                onClick={() => setConfirming(false)}
                disabled={result.status === "saving"}
              >
                Cancel
              </button>
            </div>
          </section>
        ) : (
          <div className="rs-actions">
            <button
              type="button"
              className="au-btn au-btn--primary"
              onClick={() => setConfirming(true)}
              disabled={!canCopy}
            >
              Copy schedule
            </button>
          </div>
        )}
      </main>
    </div>
  );
}

// Loads the slots of the week that starts on `start` ("YYYY-MM-DD", or null).
// `refreshKey` changes when the preview has to be loaded again.
function useWeekSlots(start, refreshKey) {
  const [state, setState] = useState({ status: "idle", slots: [], error: null });

  useEffect(() => {
    if (!start) {
      setState({ status: "idle", slots: [], error: null });
      return undefined;
    }

    let cancelled = false; // ignores an answer that arrives after a newer request
    setState({ status: "loading", slots: [], error: null });
    listWeekSlots(start)
      .then((slots) => {
        if (!cancelled) setState({ status: "ready", slots, error: null });
      })
      .catch((error) => {
        if (!cancelled) setState({ status: "error", slots: [], error });
      });

    return () => {
      cancelled = true;
    };
  }, [start, refreshKey]);

  return state;
}

// What is wrong with the choices, in the same terms as the backend rules.
function findProblems({ sourceStart, targetStart, weeks, today }) {
  const problems = [];
  if (!sourceStart) problems.push("Choose a day of the week to copy.");
  if (!targetStart) problems.push("Choose a day of the first target week.");
  if (!Number.isInteger(weeks) || weeks < 1 || weeks > MAX_WEEKS) {
    problems.push(`The number of weeks must be a whole number from 1 to ${MAX_WEEKS}.`);
  }
  if (targetStart && targetStart <= weekStart(today)) {
    problems.push("The target week must be in the future, not the current week or earlier.");
  }
  if (sourceStart && targetStart && targetStart <= sourceStart) {
    problems.push("The target week must come after the week you copy.");
  }
  return problems;
}

function plural(count, word) {
  return count === 1 ? word : `${word}s`;
}

// Turns an error of the backend into a message for the staff.
function explainCopyError(error) {
  const serverMessage = error?.message || "";

  if (error?.status === 401) {
    return { message: "Your session has expired. Please log in again.", expired: true };
  }
  if (error?.status === 403) {
    return { message: "Only the warden and the employees can copy the schedule." };
  }
  if (error?.status === 409 && serverMessage.includes("booking")) {
    return {
      message:
        "One or more target weeks already have bookings, so they cannot be replaced. Choose other target weeks.",
    };
  }
  if (error?.status === 409 && serverMessage.includes("overlap")) {
    return {
      message:
        "The copied slots would overlap other slots outside the target weeks. Check the schedule and try again.",
    };
  }
  return { message: serverMessage || "Something went wrong while copying the schedule." };
}

// The slots of the source week, day by day (Monday to Sunday).
function WeekPreview({ start, state }) {
  if (!start) {
    return <p className="rs-note">Pick a date to see the slots of that week.</p>;
  }
  if (state.status === "loading") {
    return (
      <p className="rs-note" role="status">
        Loading the slots…
      </p>
    );
  }
  if (state.status === "error") {
    return (
      <p className="rs-note rs-note--error" role="alert">
        {state.error?.message || "The slots of this week could not be loaded."}
      </p>
    );
  }
  if (state.slots.length === 0) {
    return (
      <p className="rs-note rs-note--warn">
        <strong>This week has no slots.</strong> Choose a week that has slots to copy.
      </p>
    );
  }

  const byDay = new Map();
  for (const slot of state.slots) {
    const day = hutDay(slot.start_time);
    byDay.set(day, [...(byDay.get(day) ?? []), slot]);
  }

  return (
    <section className="rs-days-scroll" aria-label="Scrollable weekly slot preview">
      <ul className="rs-days" aria-label="Slots of the week to copy">
        {Array.from({ length: 7 }, (_, index) => addDays(start, index)).map((day) => {
          const slots = (byDay.get(day) ?? []).sort((a, b) => a.start_time.localeCompare(b.start_time));
          return (
            <li key={day} className="rs-day">
              <span className="rs-day-name">{formatShortDay(day)}</span>
              {slots.length === 0 ? (
                <span className="rs-day-empty">No slots</span>
              ) : (
                <span className="rs-times">
                  {slots.map((slot) => (
                    <span key={slot.id} className="rs-time">
                      {formatTimeRange(slot.start_time, slot.end_time)}
                    </span>
                  ))}
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

// How many slots the first target week has now (they are replaced by the copy).
function TargetNote({ state }) {
  if (state.status === "loading") {
    return (
      <p className="rs-note" role="status">
        Checking the first target week…
      </p>
    );
  }
  if (state.status === "error") {
    return (
      <p className="rs-note rs-note--error" role="alert">
        {state.error?.message || "The first target week could not be checked."}
      </p>
    );
  }
  if (state.status === "ready" && state.slots.length > 0) {
    return (
      <p className="rs-note rs-note--warn">
        The first target week has {state.slots.length} {plural(state.slots.length, "slot")}.
        They will be replaced.
      </p>
    );
  }
  if (state.status === "ready") {
    return <p className="rs-note">The first target week has no slots yet.</p>;
  }
  return null;
}
