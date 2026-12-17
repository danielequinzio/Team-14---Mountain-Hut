import React, { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import PartyFields from "../components/PartyFields";
import { emptyParty, partyPayload, validateParty } from "../components/partyUtils";
import "./RegisterHike.css";
import {
  createCustomPoint,
  createHike,
  copyPopularHike,
  getHikePoints,
  getPopularHikes,
} from "../api";

function getErrorMessage(error) {
  return error?.message || "Something went wrong. Please try again.";
}

export default function RegisterHike() {
  const navigate = useNavigate();
  const [mode, setMode] = useState("popular");
  const [popularHikes, setPopularHikes] = useState([]);
  const [points, setPoints] = useState([]);
  const [selectedPopularId, setSelectedPopularId] = useState("");
  const [name, setName] = useState("");
  const [destination, setDestination] = useState("");
  const [routeDescription, setRouteDescription] = useState("");
  const [selectedPointIds, setSelectedPointIds] = useState([]);
  const [customPointName, setCustomPointName] = useState("");
  const [departure, setDeparture] = useState("");
  const [expectedReturn, setExpectedReturn] = useState("");
  const [party, setParty] = useState(emptyParty);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  const selectedPopular = useMemo(
    () => popularHikes.find((hike) => String(hike.id) === String(selectedPopularId)),
    [popularHikes, selectedPopularId]
  );

  useEffect(() => {
    let active = true;
    async function loadOptions() {
      setLoading(true);
      setError("");
      try {
        const [hikes, availablePoints] = await Promise.all([
          getPopularHikes(),
          getHikePoints(),
        ]);
        if (!active) return;
        setPopularHikes(Array.isArray(hikes) ? hikes : []);
        setPoints(Array.isArray(availablePoints) ? availablePoints : []);
        if (Array.isArray(hikes) && hikes.length) setSelectedPopularId(String(hikes[0].id));
        else setMode("custom");
      } catch (loadError) {
        if (active) setError(getErrorMessage(loadError));
      } finally {
        if (active) setLoading(false);
      }
    }
    void loadOptions();
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (mode !== "popular" || !selectedPopular) return;
    setName(selectedPopular.name || "");
    setDestination(selectedPopular.destination_name || "");
    setRouteDescription((selectedPopular.description ?? selectedPopular.route_description) || "");
    setSelectedPointIds((selectedPopular.points || []).map((point) => point.id));
  }, [mode, selectedPopular]);

  function switchMode(nextMode) {
    setMode(nextMode);
    setError("");
    setSuccess(false);
    if (nextMode === "custom") {
      setName("");
      setDestination("");
      setRouteDescription("");
      setSelectedPointIds([]);
    }
  }

  function togglePoint(pointId) {
    setSelectedPointIds((current) => current.includes(pointId)
      ? current.filter((id) => id !== pointId)
      : [...current, pointId]);
  }

  async function addCustomPoint() {
    const trimmed = customPointName.trim();
    if (!trimmed) return;
    setError("");
    try {
      const created = await createCustomPoint(trimmed);
      setPoints((current) => [...current, created].sort((a, b) => a.name.localeCompare(b.name)));
      setSelectedPointIds((current) => [...current, created.id]);
      setCustomPointName("");
    } catch (pointError) {
      setError(getErrorMessage(pointError));
    }
  }

  function validateSchedule() {
    if (!departure || !expectedReturn) return "Enter both your planned departure and expected return.";
    if (new Date(expectedReturn) <= new Date(departure)) {
      return "Expected return must be later than departure.";
    }
    return "";
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess(false);

    const scheduleError = validateSchedule();
    if (scheduleError) {
      setError(scheduleError);
      return;
    }
    if (mode === "custom" && (!name.trim() || !destination.trim() || !routeDescription.trim())) {
      setError("Complete the hike name, destination and route description.");
      return;
    }
    if (mode === "popular" && !selectedPopular) {
      setError("Choose one of the available popular hikes.");
      return;
    }
    const partyError = validateParty(party);
    if (partyError) {
      setError(partyError);
      return;
    }

    // The backend assumes naive datetime values are Europe/Rome local time.
    const schedule = {
      start_time: `${departure}:00`,
      expected_arrival: `${expectedReturn}:00`,
      ...partyPayload(party),
    };

    setSubmitting(true);
    try {
      if (mode === "popular") {
        await copyPopularHike({ hikeId: selectedPopular.id, ...schedule });
      } else {
        await createHike({
          name: name.trim(),
          destination_name: destination.trim(),
          description: routeDescription.trim(),
          ...schedule,
          point_ids: selectedPointIds,
        });
      }
      setSuccess(true);
      navigate("/my-bookings?view=hikes", { state: { registered: true } });
    } catch (submitError) {
      setError(getErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  }

  const selectedPopularPoints = selectedPopular?.points || [];
  const displayedPoints = mode === "popular" ? selectedPopularPoints : points;
  const partyStep = mode === "custom" ? "03" : "02";
  const scheduleStep = mode === "custom" ? "04" : "03";

  return (
    <div className="app-shell hike-page">
      <header className="topbar">
        <Link to="/" className="brand hike-brand" aria-label="Rifugio Alpe Serena home">
          <div className="brand-mark">R</div>
          <span><strong>RIFUGIO ALPE SERENA</strong><span>Western Alps · Piedmont</span></span>
        </Link>
        <nav className="hike-nav" aria-label="Hiker navigation">
          <Link to="/booking">Booking</Link>
          <Link to="/my-bookings">My bookings</Link>
          <Link to="/my-hikes" aria-current="page">My hikes</Link>
        </nav>
      </header>

      <main className="main-content hike-content">
        <div className="intro hike-intro">
          <div>
            <span className="eyebrow">MOUNTAIN SAFETY</span>
            <h1>Register your hike</h1>
            <p>Tell the hut where you are heading and when you expect to return. This information helps us act if you do not return as planned.</p>
          </div>
        </div>

        <form className="hike-form" onSubmit={handleSubmit}>
          <section className="panel hike-panel">
            <div className="panel-heading">
              <div><span className="step">01</span><h2>Choose your hike</h2></div>
              <span className="hint">Start with a popular route or create your own</span>
            </div>
            <div className="hike-mode-switch" role="group" aria-label="Hike type">
              <button type="button" className={mode === "popular" ? "active" : ""} onClick={() => switchMode("popular")}>Popular hikes</button>
              <button type="button" className={mode === "custom" ? "active" : ""} onClick={() => switchMode("custom")}>Custom hike</button>
            </div>

            {loading ? <p className="hike-muted">Loading available hikes and passage points…</p> : mode === "popular" ? (
              <div className="hike-field">
                <label htmlFor="popular-hike">Select a predefined hike</label>
                <select id="popular-hike" value={selectedPopularId} onChange={(event) => setSelectedPopularId(event.target.value)} disabled={!popularHikes.length}>
                  {!popularHikes.length && <option value="">No popular hikes available</option>}
                  {popularHikes.map((hike) => <option key={hike.id} value={hike.id}>{hike.name} — {hike.destination_name}</option>)}
                </select>
                {selectedPopular && <div className="popular-summary">
                  <div><span>DESTINATION</span><strong>{selectedPopular.destination_name}</strong></div>
                  <div><span>AVERAGE DURATION</span><strong>{selectedPopular.duration_minutes} min</strong></div>
                  {(selectedPopular.description || selectedPopular.route_description) && <p>{selectedPopular.description || selectedPopular.route_description}</p>}
                  <div className="hike-point-chips">{selectedPopularPoints.map((point) => <span key={point.id}>{point.name}</span>)}</div>
                </div>}
                {!popularHikes.length && <p className="hike-muted">You can register a custom hike instead.</p>}
              </div>
            ) : (
              <div className="hike-fields-grid">
                <div className="hike-field">
                  <label htmlFor="hike-name">Hike name <em>*</em></label>
                  <input id="hike-name" value={name} onChange={(event) => setName(event.target.value)} placeholder="e.g. Viso Mozzo loop" maxLength={120} required />
                </div>
                <div className="hike-field">
                  <label htmlFor="hike-destination">Destination <em>*</em></label>
                  <input id="hike-destination" value={destination} onChange={(event) => setDestination(event.target.value)} placeholder="e.g. Lago Chiaretto" maxLength={160} required />
                </div>
                <div className="hike-field hike-field-wide">
                  <label htmlFor="hike-route">Route description <em>*</em></label>
                  <textarea id="hike-route" value={routeDescription} onChange={(event) => setRouteDescription(event.target.value)} placeholder={'Describe your planned route, e.g. “via the Chiaretto lake”'} rows={3} maxLength={1000} required />
                </div>
              </div>
            )}
          </section>

          {mode === "custom" && <section className="panel hike-panel">
            <div className="panel-heading">
              <div><span className="step">02</span><h2>Passage points</h2></div>
              <span className="hint">Optional waypoints along your route</span>
            </div>
            <p className="hike-section-copy">Select known points of interest or add a custom passage point.</p>
            {points.length ? <div className="hike-point-list">
              {points.map((point) => <label className="hike-point-option" key={point.id}>
                <input type="checkbox" checked={selectedPointIds.includes(point.id)} onChange={() => togglePoint(point.id)} />
                <span>{point.name}</span>
                {point.predefined && <small>Point of interest</small>}
              </label>)}
            </div> : <p className="hike-muted">No predefined passage points are currently available.</p>}
            <div className="hike-add-point">
              <input aria-label="Custom passage point name" value={customPointName} onChange={(event) => setCustomPointName(event.target.value)} placeholder="Add a passage point…" maxLength={120} />
              <button type="button" className="secondary-button" onClick={addCustomPoint} disabled={!customPointName.trim()}>Add point</button>
            </div>
          </section>}

          <section className="panel hike-panel">
            <div className="panel-heading">
              <div><span className="step">{partyStep}</span><h2>Your party</h2></div>
              <span className="hint">Optional, you can add or change it until the hike starts</span>
            </div>
            <PartyFields party={party} onChange={setParty} disabled={submitting} />
          </section>

          <section className="panel hike-panel">
            <div className="panel-heading">
              <div><span className="step">{scheduleStep}</span><h2>Departure and return</h2></div>
              <span className="hint">All times are local to the hut (Europe/Rome)</span>
            </div>
            <div className="hike-fields-grid">
              <div className="hike-field">
                <label htmlFor="hike-departure">Planned departure <em>*</em></label>
                <input id="hike-departure" type="datetime-local" value={departure} onChange={(event) => setDeparture(event.target.value)} required />
              </div>
              <div className="hike-field">
                <label htmlFor="hike-return">Expected return <em>*</em></label>
                <input id="hike-return" type="datetime-local" value={expectedReturn} onChange={(event) => setExpectedReturn(event.target.value)} min={departure || undefined} required />
              </div>
            </div>
            <div className="hike-safety-note"><span aria-hidden="true">ⓘ</span><p>If your route or return time changes, please contact the hut. The expected return time is used to identify hikers who may be overdue.</p></div>
          </section>

          {error && <div className="hike-alert error" role="alert">{error}</div>}
          {success && <div className="hike-alert success" role="status">Your hike has been registered.</div>}
          <div className="hike-submit-row" style={{ justifyContent: "flex-end" }}>
            <button type="submit" className="confirm-button" disabled={loading || submitting || (mode === "popular" && !selectedPopular)}>
              {submitting ? "Registering…" : "Register hike"}<span aria-hidden="true">→</span>
            </button>
          </div>
        </form>
      </main>
    </div>
  );
}
