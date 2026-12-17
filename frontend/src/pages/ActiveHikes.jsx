import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ROLES } from "../auth/roles";
import HikeCard from "../components/HikeCard";
import NavBar from "../components/NavBar";
import { listActiveHikes } from "../staff/hikesApi";
import { formatMoment, minutesToStart, returnStatus, sortByReturn } from "../staff/hikeUtils";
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
  const { user } = useAuth();
  const isWarden = user?.role === ROLES.WARDEN; // only the warden sees the party and emergency details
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
                    <li key={hike.id}>
                      <HikeCard hike={toCardHike(hike)} now={now} canSeeDetails={isWarden} />
                    </li>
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

// A hike as the backend sends it -> the shape HikeCard expects. The route is the points the
// hike goes through and then the destination, unless the last point already is the destination.
function toCardHike(hike) {
  const route = hike.points.map((point) => point.name);
  if (route.at(-1) !== hike.destination_name) route.push(hike.destination_name);

  return {
    id: hike.id,
    hiker: { name: `${hike.hiker_name} ${hike.hiker_surname}`, username: hike.hiker_username },
    destination: hike.destination_name,
    route,
    departure_time: hike.start_time,
    expected_return: hike.expected_arrival,
    party_size: hike.party_size,
    emergency_contact: hike.emergency_contact ?? null,
    participants: (hike.party_members ?? []).map((member) => ({
      id: member.id,
      name: `${member.name} ${member.surname}`,
      phone: member.phone_number,
    })),
  };
}
