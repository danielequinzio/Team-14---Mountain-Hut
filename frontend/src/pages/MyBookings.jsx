import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams, useLocation } from "react-router-dom";
import NavBar from "../components/NavBar";
import { getMyBookings, getMyHikes, markHikeSafeArrival, updateHikeParty } from "../api";
import PartyFields, { PartySummary } from "../components/PartyFields";
import { emptyParty, partyFromHike, partyPayload, validateParty } from "../components/partyUtils";
import "./MyBookings.css";

function formatTime(value) {
  if (!value) return null;
  return String(value).slice(0, 5);
}

function formatDate(value) {
  if (!value) return null;
  const datePart = String(value).slice(0, 10);
  const parsed = new Date(`${datePart}T12:00:00`);
  if (Number.isNaN(parsed.getTime())) return datePart;
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric", month: "long", year: "numeric",
  }).format(parsed);
}

function formatHutDateTime(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value).replace("T", " ").slice(0, 16);
  return new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium", timeStyle: "short", timeZone: "Europe/Rome",
  }).format(date);
}

function hasValue(value) {
  return value !== undefined && value !== null && value !== "";
}

function startsInFuture(hike) {
  const start = new Date(hike.start_time);
  return Number.isFinite(start.getTime()) && start.getTime() > Date.now();
}

function wasCancelledBeforeDeparture(hike) {
  return hike.cancelled === true;
}
// The current time at the hut as "YYYY-MM-DD HH:MM:SS" (the "sv-SE" locale writes it this way)
function nowInHut() {
  return new Date().toLocaleString("sv-SE", { timeZone: "Europe/Rome", hour12: false });
}

// slot_date and slot_time_start are in hut time, so they compare with nowInHut() as text.
// A booking without a date or time is treated as not started, so it can still be managed.
function hasStarted(booking) {
  if (!hasValue(booking.slot_date) || !hasValue(booking.slot_time_start)) return false;
  const start = `${String(booking.slot_date).slice(0, 10)} ${String(booking.slot_time_start).slice(0, 8)}`;
  return nowInHut() >= start;
}


export default function MyBookings() {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialView = searchParams.get("view");
  const [activeView, setActiveView] = useState(
    initialView === "hikes" || initialView === "travel-log" ? initialView : "bookings"
  );
  const [bookings, setBookings] = useState([]);
  const [hikes, setHikes] = useState([]);
  const [bookingsLoading, setBookingsLoading] = useState(true);
  const [hikesLoading, setHikesLoading] = useState(true);
  const [bookingsError, setBookingsError] = useState("");
  const [hikesError, setHikesError] = useState("");
  const [completingHikeId, setCompletingHikeId] = useState(null);
  const [pendingHike, setPendingHike] = useState(null);
  const [hikeActionError, setHikeActionError] = useState("");
  const [hikeActionSuccess, setHikeActionSuccess] = useState("");
  const [editingPartyId, setEditingPartyId] = useState(null);
  const [partyDraft, setPartyDraft] = useState(emptyParty);
  const [partySaving, setPartySaving] = useState(false);
  const [partyError, setPartyError] = useState("");
  const [showRegisteredMessage, setShowRegisteredMessage] = useState(
    Boolean(location.state?.registered)
  );

  const loadBookings = useCallback(async () => {
    setBookingsLoading(true);
    setBookingsError("");
    try {
      const result = await getMyBookings();
      setBookings(Array.isArray(result) ? result : []);
    } catch (error) {
      setBookingsError(/401|403|not authenticated|unauthorized/i.test(error.message)
        ? "Please log in with your hiker account to see your bookings."
        : error.message || "Could not load your bookings.");
    } finally {
      setBookingsLoading(false);
    }
  }, []);

  const loadHikes = useCallback(async () => {
    setHikesLoading(true);
    setHikesError("");
    try {
      const result = await getMyHikes();
      setHikes(Array.isArray(result) ? result : []);
    } catch (error) {
      setHikesError(/401|403|not authenticated|unauthorized/i.test(error.message)
        ? "Please log in with your hiker account to see your registered hikes."
        : error.message || "Could not load your registered hikes.");
    } finally {
      setHikesLoading(false);
    }
  }, []);

  useEffect(() => {
    loadBookings();
    loadHikes();
  }, [loadBookings, loadHikes]);

  // Clear the router state so the "registered" message doesn't come back on refresh.
  useEffect(() => {
    if (location.state?.registered) {
      navigate(`${location.pathname}${location.search}`, { replace: true, state: null });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Auto-hide the "hike registered" message after 5 seconds.
  useEffect(() => {
    if (!showRegisteredMessage) return undefined;
    const timer = setTimeout(() => setShowRegisteredMessage(false), 5000);
    return () => clearTimeout(timer);
  }, [showRegisteredMessage]);

  // Auto-hide the hike action success message (completed/cancelled) after 5 seconds.
  useEffect(() => {
    if (!hikeActionSuccess) return undefined;
    const timer = setTimeout(() => setHikeActionSuccess(""), 5000);
    return () => clearTimeout(timer);
  }, [hikeActionSuccess]);

  useEffect(() => {
    const view = searchParams.get("view");
    setActiveView(view === "hikes" || view === "travel-log" ? view : "bookings");
  }, [searchParams]);

  function switchView(view) {
    setActiveView(view);
    setHikeActionError("");
    setSearchParams(view === "bookings" ? {} : { view }, { replace: false });
  }

  function handleSafeArrival(hike) {
    setHikeActionError("");
    setPendingHike(hike);
  }

  async function confirmSafeArrival() {
    const hike = pendingHike;
    if (!hike) return;

    setCompletingHikeId(hike.id);
    setHikeActionError("");
    setHikeActionSuccess("");

    try {
      const updatedHike = await markHikeSafeArrival(hike.id);
      setHikes((current) =>
        current.map((item) => item.id === hike.id
          ? { ...item, ...updatedHike, arrived: true }
          : item)
      );
      switchView("travel-log");
      setHikeActionSuccess(
        updatedHike.cancelled
          ? "Your hike was cancelled and moved to the Travel Log."
          : "Your safe arrival was confirmed and the hike was moved to the Travel Log."
      );
    } catch (error) {
      setHikeActionError(error.message || "Could not confirm the hike.");
    } finally {
      setCompletingHikeId(null);
      setPendingHike(null);
    }
  }

  // MH-23: the party can be given and changed until the hike starts
  function startEditParty(hike) {
    setEditingPartyId(hike.id);
    setPartyDraft(partyFromHike(hike));
    setPartyError("");
  }

  function cancelEditParty() {
    setEditingPartyId(null);
    setPartyError("");
  }

  async function saveParty(hike) {
    const problem = validateParty(partyDraft);
    if (problem) {
      setPartyError(problem);
      return;
    }
    setPartySaving(true);
    setPartyError("");
    try {
      const updatedHike = await updateHikeParty(hike.id, partyPayload(partyDraft));
      setHikes((current) =>
        current.map((item) => (item.id === hike.id ? { ...item, ...updatedHike } : item))
      );
      setEditingPartyId(null);
      setHikeActionSuccess("Party details saved.");
    } catch (error) {
      setPartyError(error.message || "Could not save the party details.");
    } finally {
      setPartySaving(false);
    }
  }

  const pageError = activeView === "bookings" ? bookingsError : hikesError;
  const loading = activeView === "bookings" ? bookingsLoading : hikesLoading;
  const retry = activeView === "bookings" ? loadBookings : loadHikes;
  const plannedHikes = hikes.filter((hike) => !hike.arrived);
  const travelLogHikes = hikes.filter((hike) => hike.arrived);
  const visibleHikes = activeView === "travel-log" ? travelLogHikes : plannedHikes;

  return (
    <div className="app-shell">
      <NavBar />
      <main className="my-bookings-page">
        <div className="my-bookings-container">
          <div className="my-bookings-heading">
            <p className="my-bookings-eyebrow">YOUR ACCOUNT</p>
            <h1>My Bookings</h1>
            <p>View and manage your table reservations and registered mountain hikes.</p>
          </div>

          <div className="account-view-tabs" role="tablist" aria-label="Your reservations and hikes">
            <button
              type="button"
              role="tab"
              id="reserved-tables-tab"
              aria-selected={activeView === "bookings"}
              aria-controls="account-view-panel"
              className={`account-view-tab ${activeView === "bookings" ? "is-active" : ""}`}
              onClick={() => switchView("bookings")}
            >
              Reserved tables <span>{bookings.length}</span>
            </button>
            <button
              type="button"
              role="tab"
              id="registered-hikes-tab"
              aria-selected={activeView === "hikes"}
              aria-controls="account-view-panel"
              className={`account-view-tab ${activeView === "hikes" ? "is-active" : ""}`}
              onClick={() => switchView("hikes")}
            >
              Registered hikes <span>{plannedHikes.length}</span>
            </button>
            <button
              type="button"
              role="tab"
              id="travel-log-tab"
              aria-selected={activeView === "travel-log"}
              aria-controls="account-view-panel"
              className={`account-view-tab ${activeView === "travel-log" ? "is-active" : ""}`}
              onClick={() => switchView("travel-log")}
            >
              Travel Log <span>{travelLogHikes.length}</span>
            </button>
          </div>

          {showRegisteredMessage && activeView === "hikes" && (
            <section className="my-bookings-message hike-registration-success" role="status">
              Your hike was registered successfully.
            </section>
          )}
          {hikeActionSuccess && (
            <section className="my-bookings-message hike-registration-success" role="status">
              {hikeActionSuccess}
            </section>
          )}

          <div id="account-view-panel" role="tabpanel" aria-labelledby={
            activeView === "travel-log" ? "travel-log-tab"
              : activeView === "hikes" ? "registered-hikes-tab" : "reserved-tables-tab"
          }>
            {pageError && (
              <section className="my-bookings-message" role="alert">
                <p>{pageError}</p>
                {/Please log in/i.test(pageError) ? (
                  <Link className="my-bookings-primary-link" to="/login">Log in</Link>
                ) : (
                  <button className="my-bookings-secondary-button" onClick={retry}>Try again</button>
                )}
              </section>
            )}

            {loading ? (
              <section className="my-bookings-message">
                {activeView === "hikes" ? "Loading your registered hikes…" : "Loading your bookings…"}
              </section>
            ) : !pageError && activeView === "bookings" && bookings.length === 0 ? (
              <section className="my-bookings-empty">
                <div className="my-bookings-empty-icon">▣</div>
                <h2>No bookings yet</h2>
                <p>Your table reservations will appear here once you book a table.</p>
                <Link className="my-bookings-primary-link" to="/booking">Book a table</Link>
              </section>
            ) : !pageError && activeView === "bookings" ? (
              <section className="my-bookings-list">
                <div className="my-bookings-list-heading">
                  <h2>Your reservations</h2>
                  <span>{bookings.length} {bookings.length === 1 ? "booking" : "bookings"}</span>
                </div>
                {bookings.map((booking, index) => {
                  const date = formatDate(booking.slot_date);
                  const startTime = formatTime(booking.slot_time_start);
                  const endTime = formatTime(booking.slot_time_end);
                  const requirements = Array.isArray(booking.requirements)
                    ? booking.requirements.filter((item) => item && typeof item === "object" && hasValue(item.description))
                    : [];
                  const tables = Array.isArray(booking.tables) ? booking.tables : [];
                  return (
                    <article className="my-booking-card" key={booking.id ?? index}>
                      <div className="my-booking-main">
                        <div className="my-booking-date">
                          <span className="my-booking-date-icon">▣</span>
                          <div>
                            <span className="my-booking-label">RESERVATION</span>
                            <h3>{hasValue(booking.id) ? `Booking #${booking.id}` : `Booking ${index + 1}`}</h3>
                          </div>
                        </div>
                        <div className="my-booking-details">
                          {date && <div>
                            <span className="my-booking-label">DATE</span>
                            <strong>{date}</strong>
                          </div>}
                          {startTime && <div>
                            <span className="my-booking-label">START TIME</span>
                            <strong>{startTime}</strong>
                          </div>}
                          {endTime && <div>
                            <span className="my-booking-label">END TIME</span>
                            <strong>{endTime}</strong>
                          </div>}
                          {hasValue(booking.party_size) && <div>
                            <span className="my-booking-label">PARTY SIZE</span>
                            <strong>{booking.party_size} {booking.party_size === 1 ? "guest" : "guests"}</strong>
                          </div>}
                          {tables.length > 0 && <div>
                            <span className="my-booking-label">ASSIGNED TABLES</span>
                            <strong>{tables.map((table) => `#${table.number}${hasValue(table.seats) ? ` (${table.seats} seats)` : ""}`).join(", ")}</strong>
                          </div>}
                        </div>
                        {requirements.length > 0 && (
                          <section className="my-booking-requirements">
                            <span className="my-booking-label">SPECIAL REQUIREMENTS</span>
                            <div className="my-booking-requirements-list">
                              {requirements.map((requirement, requirementIndex) => (
                                <article className="my-booking-requirement" key={requirement.id ?? requirementIndex}>
                                  <div className="my-booking-requirement-heading">
                                    <strong>Requirement {requirementIndex + 1}</strong>
                                    {requirement.allergies === true 
                                    ? <span className="allergy-status">Allergy flagged</span> 
                                    : requirement.allergies === false ? <span className="dietary-status">Dietary requirement</span> 
                                    : null
                                    }
                                  </div>
                                  <p className="my-booking-requirement-description">{requirement.description}</p>
                                </article>
                              ))}
                            </div>
                          </section>
                        )}
                      </div>
                      {hasStarted(booking) ? (
                        <p className="my-booking-actions-locked">Actions not allowed for past bookings</p>
                      ) : (
                        <div className="my-booking-actions">
                          <button type="button" className="my-bookings-secondary-button"
                            onClick={() => navigate("/my-bookings/edit", { state: { booking } })}>
                            Edit booking
                          </button>
                          <Link className="my-bookings-danger-button"
                            to={`/cancel-booking/${booking.id}`}
                            aria-label={`Review cancellation for booking ${booking.id}`}>
                            Cancel booking
                          </Link>
                        </div>
                      )}
                    </article>
                  );
                })}
              </section>
            ) : !pageError && activeView !== "bookings" && visibleHikes.length === 0 ? (
              <section className="my-bookings-empty">
                <div className="my-bookings-empty-icon" aria-hidden="true">{activeView === "travel-log" ? "✓" : "⌁"}</div>
                <h2>{activeView === "travel-log" ? "No completed hikes yet" : "No registered hikes yet"}</h2>
                <p>{activeView === "travel-log"
                  ? "Hikes you safely complete or cancel will appear here."
                  : "Your planned mountain excursions will appear here after you register them."}</p>
                {activeView === "hikes" && (
                  <Link className="my-bookings-primary-link" to="/register-hike">Register a hike</Link>
                )}
              </section>
            ) : !pageError && activeView !== "bookings" ? (
              <section className="my-bookings-list">
                <div className="my-bookings-list-heading">
                  <h2>{activeView === "travel-log" ? "Your travel log" : "Your registered hikes"}</h2>
                  <span>{visibleHikes.length} {visibleHikes.length === 1 ? "hike" : "hikes"}</span>
                </div>
                {hikeActionError && (
                  <section className="my-bookings-message" role="alert">{hikeActionError}</section>
                )}
                {visibleHikes.map((hike) => {
                  const routeDescription = hike.description ?? hike.route_description;
                  const points = Array.isArray(hike.points) ? hike.points : [];
                  const cancelled = hike.arrived && wasCancelledBeforeDeparture(hike);
                  const canEditParty = !hike.arrived && startsInFuture(hike);
                  const editingParty = editingPartyId === hike.id;
                  const hasParty = Boolean(hike.party_size) || (hike.party_members || []).length > 0;
                  return (
                    <article className="my-booking-card registered-hike-card" key={hike.id}>
                      <div className="registered-hike-main">
                        <div className="registered-hike-heading">
                          <div>
                            <span className="my-booking-label">HIKE {hasValue(hike.id) ? `#${hike.id}` : "REGISTRATION"}</span>
                            <h3>{hike.name || "Mountain hike"}</h3>
                          </div>
                        </div>
                        <p className="registered-hike-destination">Destination <strong>{hike.destination_name || "—"}</strong></p>
                        {routeDescription && <p className="registered-hike-route">{routeDescription}</p>}
                        <div className="registered-hike-times">
                          <div><span className="my-booking-label">DEPARTURE</span><strong>{formatHutDateTime(hike.start_time)}</strong></div>
                          <div><span className="my-booking-label">EXPECTED RETURN</span><strong>{formatHutDateTime(hike.expected_arrival)}</strong></div>
                        </div>
                        {points.length > 0 && <div className="registered-hike-points">
                          <span className="my-booking-label">PASSAGE POINTS</span>
                          <div>{points.map((point) => <span key={point.id}>{point.name}</span>)}</div>
                        </div>}
                        <div className="registered-hike-party">
                          <span className="my-booking-label">PARTY</span>
                          {editingParty ? (
                            <form
                              className="registered-hike-party-form"
                              onSubmit={(event) => {
                                event.preventDefault();
                                void saveParty(hike);
                              }}
                            >
                              <PartyFields party={partyDraft} onChange={setPartyDraft} disabled={partySaving} />
                              {partyError && <p className="registered-hike-party-error" role="alert">{partyError}</p>}
                              <div className="registered-hike-party-actions">
                                <button type="submit" className="my-bookings-primary-link registered-hike-complete-button" disabled={partySaving}>
                                  {partySaving ? "Saving…" : "Save party"}
                                </button>
                                <button type="button" className="my-bookings-secondary-button" onClick={cancelEditParty} disabled={partySaving}>
                                  Cancel
                                </button>
                              </div>
                            </form>
                          ) : (
                            <PartySummary hike={hike} />
                          )}
                        </div>
                      </div>
                      {!hike.arrived && !editingParty && (
                        <div className="registered-hike-actions">
                          {canEditParty && !editingParty && (
                            <button
                              type="button"
                              className="my-bookings-secondary-button"
                              onClick={() => startEditParty(hike)}
                            >
                              {hasParty ? "Edit party" : "Add party"}
                            </button>
                          )}
                          <button
                            type="button"
                            className="my-bookings-primary-link registered-hike-complete-button"
                            onClick={() => handleSafeArrival(hike)}
                            disabled={completingHikeId === hike.id}
                          >
                            {completingHikeId === hike.id ? "Saving…" : "Mark as completed"}
                          </button>
                        </div>
                      )}
                    </article>
                  );
                })}
                {activeView === "hikes" && (
                  <div className="registered-hike-add">
                    <Link className="my-bookings-primary-link" to="/register-hike">Register another hike</Link>
                  </div>
                )}
              </section>
            ) : null}
          </div>
        </div>
      </main>

      {pendingHike && (() => {
        const notStarted = startsInFuture(pendingHike);
        const saving = completingHikeId === pendingHike.id;
        return (
          <div
            className="hike-confirm-backdrop"
            role="presentation"
            onMouseDown={(event) => {
              if (event.target === event.currentTarget && !saving) setPendingHike(null);
            }}
          >
            <section
              className="hike-confirm-modal"
              role="alertdialog"
              aria-modal="true"
              aria-labelledby="hike-confirm-title"
              aria-describedby="hike-confirm-description"
            >
              <div className="hike-confirm-icon">{notStarted ? "!" : "✓"}</div>
              <h2 id="hike-confirm-title">
                {notStarted ? "Confirm cancellation" : "Confirm safe arrival"}
              </h2>
              <strong>
                {notStarted
                  ? "This hike has not started yet."
                  : "Have you safely returned from this hike?"}
              </strong>
              <p id="hike-confirm-description">
                {notStarted
                  ? "Marking it as completed will record it as cancelled and move it to your Travel Log."
                  : "The hike will be marked as completed and moved to your Travel Log."}
              </p>
              <div className="hike-confirm-actions">
                <button
                  type="button"
                  className="hike-confirm-secondary"
                  disabled={saving}
                  onClick={() => setPendingHike(null)}
                >
                  {notStarted ? "No, keep it" : "Not yet"}
                </button>
                <button
                  type="button"
                  className={notStarted ? "hike-confirm-danger" : "hike-confirm-primary"}
                  disabled={saving}
                  onClick={confirmSafeArrival}
                >
                  {saving ? "Saving…" : notStarted ? "Yes, cancel hike" : "Yes, I'm back safe"}
                </button>
              </div>
            </section>
          </div>
        );
      })()}
    </div>
  );
}
