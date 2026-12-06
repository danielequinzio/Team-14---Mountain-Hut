import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import NavBar from "../components/NavBar";
import { listActiveHikes } from "../staff/hikesApi";
import {
  DUE_SOON_MINUTES,
  formatDuration,
  formatMoment,
  minutesToStart,
  returnStatus,
  sortByReturn,
} from "../staff/hikeUtils";
import { formatTime } from "../staff/slotUtils";
import "../auth/auth.css";
import "../staff/staff.css";
import "./ActiveHikes.css";

const RELOAD_MS = 60_000; // the list is loaded again every minute
const CLOCK_MS = 30_000; // "late by" and "back in" are recalculated every 30 seconds

// Staff page (employee and warden): the hikers who are on a hike right now, so the staff
// can keep an eye on when they are expected back. A hike whose expected return has passed
// is marked as late and shown first. The page is read-only.
export default function ActiveHikes() {
  const [hikes, setHikes] = useState([]);
  const [status, setStatus] = useState("loading"); // loading | ready | error
  const [error, setError] = useState(null);
  const [refreshProblem, setRefreshProblem] = useState(null); // a reload in the background failed
  const [updatedAt, setUpdatedAt] = useState(null);
  const [now, setNow] = useState(() => Date.now());
  const requestId = useRef(0); // ignores answers that arrive after a newer request

  useEffect(() => {
    document.title = "Active hikes · Mountain Hut";
  }, []);

  // `quiet`: a reload in the background, it keeps the list on screen
  const load = useCallback(async (quiet = false) => {
    const id = ++requestId.current;
    if (!quiet) {
      setStatus("loading");
      setError(null);
    }

    try {
      const list = await listActiveHikes();
      if (id !== requestId.current) return; // a newer request replaced this one
      setHikes(list);
      setUpdatedAt(Date.now());
      setNow(Date.now());
      setRefreshProblem(null);
      setError(null);
      setStatus("ready");
    } catch (caught) {
      if (id !== requestId.current) return;
      if (quiet) {
        setRefreshProblem(caught);
      } else {
        setError(caught);
        setStatus("error");
      }
    }
  }, []);

  useEffect(() => {
    load();
    const reload = setInterval(() => load(true), RELOAD_MS);
    const clock = setInterval(() => setNow(Date.now()), CLOCK_MS);
    return () => {
      clearInterval(reload);
      clearInterval(clock);
    };
  }, [load]);

  const sorted = useMemo(() => sortByReturn(hikes), [hikes]);
  const started = sorted.filter((hike) => minutesToStart(hike.start_time, now) <= 0);
  const upcomingCount = sorted.length - started.length;
  const lateCount = started.filter((hike) => returnStatus(hike.expected_arrival, now).late).length;
  const nextBack = started.find((hike) => !returnStatus(hike.expected_arrival, now).late);

  return (
    <div className="au-page">
      <NavBar />

      <main className="st-main">
        <header className="st-header">
          <div>
            <span className="au-eyebrow">Staff</span>
            <h1>Active hikes</h1>
            <p className="st-lead">
              The hikers who are on a hike right now or leaving in the next few minutes, and when they
              are expected back. Hikers who are late are shown first.
            </p>
          </div>

          <div className="st-controls">
            <button
              type="button"
              className="au-btn au-btn--ghost"
              onClick={() => load()}
              disabled={status === "loading"}
            >
              Refresh
            </button>
            <Link to="/staff/slots" className="au-btn au-btn--ghost">
              Slots
            </Link>
          </div>
        </header>

        {status === "loading" && (
          <p className="st-state" role="status">
            Loading the active hikes…
          </p>
        )}

        {status === "error" && (
          <div className="st-state st-state--error" role="alert">
            <p>
              {error?.status === 401 ? (
                <>
                  Your session has expired. <Link to="/login" state={{ from: "/staff/active-hikes" }}>Log in again</Link>.
                </>
              ) : (
                error?.message || "Something went wrong while loading the active hikes."
              )}
            </p>
            {error?.status !== 401 && (
              <button type="button" className="au-btn au-btn--ghost" onClick={() => load()}>
                Try again
              </button>
            )}
          </div>
        )}

        {status === "ready" && (
          <>
            {refreshProblem && (
              <p className="ah-warning" role="alert">
                The list could not be updated ({refreshProblem.message || "unknown error"}). You are seeing the
                last update{updatedAt ? ` from ${formatTime(new Date(updatedAt).toISOString())}` : ""}.
              </p>
            )}

            {sorted.length === 0 ? (
              <div className="st-state">
                <p>
                  <strong>No hikers are on a hike right now.</strong>
                </p>
                <p>
                  A hike appears here a few minutes before it starts, and stays until the hiker confirms
                  the arrival.
                </p>
              </div>
            ) : (
              <>
                <dl
                  className={upcomingCount > 0 ? "st-summary ah-summary ah-summary--four" : "st-summary ah-summary"}
                  aria-label="Summary"
                >
                  <div>
                    <dt>On the mountain</dt>
                    <dd>{started.length}</dd>
                  </div>
                  {upcomingCount > 0 && (
                    <div>
                      <dt>About to leave</dt>
                      <dd>{upcomingCount}</dd>
                    </div>
                  )}
                  <div className={lateCount > 0 ? "ah-summary-late" : undefined}>
                    <dt>Late</dt>
                    <dd>{lateCount}</dd>
                  </div>
                  <div>
                    <dt>Next one back</dt>
                    <dd>{nextBack ? formatMoment(nextBack.expected_arrival, now) : "—"}</dd>
                  </div>
                </dl>

                <ul className="st-slots">
                  {sorted.map((hike) => (
                    <HikeCard key={hike.id} hike={hike} now={now} />
                  ))}
                </ul>
              </>
            )}

            {updatedAt && (
              <p className="st-hint ah-updated">
                Updated at {formatTime(new Date(updatedAt).toISOString())}. The page updates itself every minute.
              </p>
            )}
          </>
        )}
      </main>
    </div>
  );
}

function HikeCard({ hike, now }) {
  const toStart = minutesToStart(hike.start_time, now);
  const upcoming = toStart > 0; // it starts in the next few minutes
  const { late, minutes } = returnStatus(hike.expected_arrival, now);
  const dueSoon = !late && minutes <= DUE_SOON_MINUTES;

  let cardClass = "st-slot ah-hike";
  if (upcoming) cardClass += " ah-hike--upcoming";
  else if (late) cardClass += " ah-hike--late";

  return (
    <li className={cardClass}>
      <div className="st-slot-head">
        <div>
          <h3 className="st-time">
            {hike.hiker_name} {hike.hiker_surname}
          </h3>
          <p className="st-meta">{hike.hiker_username}</p>
        </div>

        {upcoming ? (
          <span className="st-badge ah-badge--upcoming">Starts in {formatDuration(toStart)}</span>
        ) : late ? (
          <span className="ah-late">
            <span aria-hidden="true">⚠</span> Late by {formatDuration(minutes)}
          </span>
        ) : (
          <span className={dueSoon ? "st-badge st-badge--warn" : "st-badge st-badge--free"}>
            {minutes === 0 ? "Due now" : `Back in about ${formatDuration(minutes)}`}
          </span>
        )}
      </div>

      <dl className="ah-details">
        <div>
          <dt>Destination</dt>
          <dd>{hike.destination_name}</dd>
        </div>
        <div>
          <dt>Hike</dt>
          <dd>{hike.name}</dd>
        </div>
        <div className="ah-wide">
          <dt>Route</dt>
          <dd>{hike.description || <span className="ah-none">No route description</span>}</dd>
        </div>
        <div className="ah-wide">
          <dt>Passing through</dt>
          <dd>
            {hike.points.length > 0 ? (
              <ul className="ah-points">
                {hike.points.map((point) => (
                  <li key={point.id}>{point.name}</li>
                ))}
              </ul>
            ) : (
              <span className="ah-none">No intermediate points</span>
            )}
          </dd>
        </div>
        <div>
          <dt>{upcoming ? "Leaves at" : "Left at"}</dt>
          <dd>{formatMoment(hike.start_time, now)}</dd>
        </div>
        <div>
          <dt>Expected back</dt>
          <dd>{formatMoment(hike.expected_arrival, now)}</dd>
        </div>
      </dl>
    </li>
  );
}
