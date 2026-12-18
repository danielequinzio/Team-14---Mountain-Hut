import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import NavBar from "../components/NavBar";
import {
  getStaffSlotBookings,
  getStaffSlotDetails,
  getEmployeeSlots,
  getHutTables,
  updateStaffBooking,
  updateStaffBookingTables,
} from "../api";
import "../auth/auth.css";
import "./staff-change-booking.css";

const emptyRequirement = () => ({ people: 1, allergies: false, description: "" });

function hutDateTime(value) {
  if (!value) return { date: "", time: "" };
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return { date: String(value).slice(0, 10), time: String(value).slice(11, 16) };
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Europe/Rome", year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).formatToParts(parsed).reduce((result, part) => ({ ...result, [part.type]: part.value }), {});
  return { date: `${parts.year}-${parts.month}-${parts.day}`, time: `${parts.hour}:${parts.minute}` };
}

// Booking stores requirement headcounts in the description (e.g. "3 people — vegetarian").
function normaliseRequirements(items) {
  return (Array.isArray(items) ? items : []).map((item) => {
    const description = String(item.description ?? "");
    const match = /^(\d+)\s+(?:person|people)\s*[—-]\s*/i.exec(description);
    return {
      people: match ? Number(match[1]) : 1,
      allergies: Boolean(item.allergies),
      description: match ? description.slice(match[0].length) : description,
    };
  });
}

function serialiseRequirements(items) {
  return items.map((item) => {
    const people = Number(item.people);
    return {
      allergies: Boolean(item.allergies),
      description: `${people} ${people === 1 ? "person" : "people"} — ${item.description.trim()}`,
    };
  });
}

function buildGuestAssignments(booking) {
  const result = [];
  let guestNumber = 1;
  (booking.tables ?? []).forEach((table) => {
    for (let seat = 0; seat < Number(table.seats || 0); seat += 1) {
      result.push({ id: `guest-${guestNumber}`, label: `Guest ${guestNumber}`, tableId: table.slot_table_id });
      guestNumber += 1;
    }
  });
  return result;
}

function displayDate(date) {
  if (!date) return "—";
  const parsed = new Date(`${date}T00:00:00`);
  return Number.isNaN(parsed.getTime()) ? date : parsed.toLocaleDateString("en-GB", {
    day: "numeric", month: "long", year: "numeric", timeZone: "Europe/Rome",
  });
}

export default function ChangeBooking() {
  const { bookingId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const slotId = searchParams.get("slotId");

  const [booking, setBooking] = useState(null);
  const [slotDetails, setSlotDetails] = useState(null);
  const [physicalTables, setPhysicalTables] = useState([]);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState("");
  const [activeTab, setActiveTab] = useState("review");

  const [detailsDraft, setDetailsDraft] = useState({ partySize: 1, requirements: [] });
  const [tableDraft, setTableDraft] = useState([]);
  const [timeDraft, setTimeDraft] = useState({ date: "", slotId: "" });
  const [availableSlots, setAvailableSlots] = useState([]);
  const [slotsLoading, setSlotsLoading] = useState(false);

  const [editing, setEditing] = useState({ details: false, tables: false, time: false });
  const [savingSection, setSavingSection] = useState("");
  const [messages, setMessages] = useState({ details: "", tables: "", time: "" });
  const [errors, setErrors] = useState({ details: "", tables: "", time: "" });
  const [draggedGuest, setDraggedGuest] = useState(null);
  // Keep the active guest in a ref as well as state: native drag events can fire
  // before React has committed the state update from onDragStart.
  const draggedGuestRef = useRef(null);

  const loadBooking = useCallback(async () => {
    if (!slotId) {
      setPageError("The source slot is missing. Return to the slot bookings list and select this reservation again.");
      setLoading(false);
      return;
    }
    setLoading(true);
    setPageError("");
    try {
      const [bookings, slot, tables] = await Promise.all([
        getStaffSlotBookings(slotId), getStaffSlotDetails(slotId), getHutTables(),
      ]);
      const current = (bookings || []).find((item) => String(item.id) === String(bookingId));
      if (!current) throw new Error("This reservation was not found in the selected time slot.");
      setBooking(current);
      setSlotDetails(slot);
      setPhysicalTables(tables || []);
      setDetailsDraft({ partySize: Number(current.party_size), requirements: normaliseRequirements(current.requirements) });
      setTableDraft(buildGuestAssignments(current));
      setTimeDraft({ date: hutDateTime(slot.start_time).date, slotId: String(slot.id) });
    } catch (error) {
      setPageError(error.message || "Could not load this reservation.");
    } finally {
      setLoading(false);
    }
  }, [bookingId, slotId]);

  useEffect(() => { loadBooking(); }, [loadBooking]);

  // Successful-save confirmations are temporary and disappear automatically.
  useEffect(() => {
    if (!messages.details && !messages.tables && !messages.time) return undefined;
    const timeout = window.setTimeout(() => {
      setMessages({ details: "", tables: "", time: "" });
    }, 5000);
    return () => window.clearTimeout(timeout);
  }, [messages.details, messages.tables, messages.time]);

  const tableCards = useMemo(() => {
    if (!slotDetails) return [];
    const physicalById = new Map(physicalTables.map((table) => [String(table.id), table]));
    return (slotDetails.tables || []).map((item) => {
      const physical = physicalById.get(String(item.table_id)) || {};
      const currentBookingSeats = (booking?.tables || []).find((assigned) => String(assigned.slot_table_id) === String(item.id))?.seats || 0;
      return {
        id: item.id,
        number: physical.number ?? item.table_id,
        location: physical.location || "",
        capacity: Number(physical.capacity ?? physical.seats ?? (Number(item.seats_free) + Number(item.seats_booked))),
        // Slot totals include this booking's existing allocation. Keep that
        // portion separate so the UI can recalculate the live draft totals.
        occupied: Number(item.seats_booked || 0),
        free: Number(item.seats_free || 0),
        currentBookingSeats: Number(currentBookingSeats),
        availableToThisBooking: Number(item.seats_free || 0) + Number(currentBookingSeats),
      };
    }).sort((a, b) => Number(a.number) - Number(b.number));
  }, [slotDetails, physicalTables, booking]);

  const detailsChanged = useMemo(() => {
    if (!booking) return false;
    return Number(detailsDraft.partySize) !== Number(booking.party_size)
      || JSON.stringify(detailsDraft.requirements) !== JSON.stringify(normaliseRequirements(booking.requirements));
  }, [booking, detailsDraft]);
  const tableChanged = useMemo(() => {
    if (!booking) return false;
    const original = buildGuestAssignments(booking).map((guest) => `${guest.id}:${guest.tableId}`).join("|");
    return original !== tableDraft.map((guest) => `${guest.id}:${guest.tableId}`).join("|");
  }, [booking, tableDraft]);
  const timeChanged = Boolean(slotDetails) && (
    timeDraft.date !== hutDateTime(slotDetails.start_time).date || String(timeDraft.slotId) !== String(slotDetails.id)
  );
  const selectedNewSlot = availableSlots.find((slot) => String(slot.id) === String(timeDraft.slotId));
  const hasTimeslotsForDate = availableSlots.length > 0;
  const hasSuitableTimeslot = availableSlots.some((slot) => Number(slot.seatsAvailable) >= Number(booking?.party_size));
  const requirementPeople = detailsDraft.requirements.reduce((sum, item) => sum + (Number(item.people) || 0), 0);
  const partySizeValid = Number.isInteger(Number(detailsDraft.partySize)) && Number(detailsDraft.partySize) >= 1;

  function setSectionError(section, message) {
    setErrors((current) => ({ ...current, [section]: message }));
  }
  function setSectionMessage(section, message) {
    setMessages((current) => ({ ...current, [section]: message }));
  }
  function startEditing(section) {
    setErrors((current) => ({ ...current, [section]: "" }));
    setMessages((current) => ({ ...current, [section]: "" }));
    setEditing((current) => ({ ...current, [section]: true }));
    if (section === "time") void loadSlotsForDate(hutDateTime(slotDetails.start_time).date);
  }

  async function saveDetails() {
    if (!partySizeValid || requirementPeople > Number(detailsDraft.partySize)) {
      setSectionError("details", requirementPeople > Number(detailsDraft.partySize)
        ? "The requirement quantities cannot exceed the party size."
        : "Enter a valid party size of at least one guest.");
      return;
    }
    if (detailsDraft.requirements.some((item) => !Number.isInteger(Number(item.people)) || Number(item.people) < 1 || !item.description.trim())) {
      setSectionError("details", "Each requirement needs a valid number of people and a description.");
      return;
    }
    setSavingSection("details"); setSectionError("details", ""); setSectionMessage("details", "");
    try {
      await updateStaffBooking(booking.id, {
        partySize: Number(detailsDraft.partySize),
        requirements: serialiseRequirements(detailsDraft.requirements),
      });
      setEditing((current) => ({ ...current, details: false }));
      setSectionMessage("details", "Booking details saved.");
      await loadBooking();
    } catch (error) {
      setSectionError("details", error.message || "Could not save booking details.");
    } finally { setSavingSection(""); }
  }

  async function saveTables() {
    const counts = new Map();
    tableDraft.forEach((guest) => counts.set(String(guest.tableId), (counts.get(String(guest.tableId)) || 0) + 1));
    if (tableDraft.length !== Number(booking.party_size)) {
      setSectionError("tables", "Every guest must be assigned to a table before saving."); return;
    }
    for (const [tableId, count] of counts.entries()) {
      const table = tableCards.find((item) => String(item.id) === tableId);
      if (!table || count > table.availableToThisBooking) {
        setSectionError("tables", `Table ${table?.number ?? tableId} does not have enough free seats.`); return;
      }
    }
    const assignments = [...counts.entries()].map(([slotTableId, seatsBooked]) => ({ slot_table_id: Number(slotTableId), seats_booked: seatsBooked }));
    setSavingSection("tables"); setSectionError("tables", ""); setSectionMessage("tables", "");
    try {
      await updateStaffBookingTables(booking.id, assignments);
      setEditing((current) => ({ ...current, tables: false }));
      setSectionMessage("tables", "Table assignments saved.");
      await loadBooking();
    } catch (error) {
      setSectionError("tables", error.message || "Could not save table assignments.");
    } finally { setSavingSection(""); }
  }

  async function loadSlotsForDate(date) {
    setTimeDraft((current) => ({ ...current, date, slotId: "" }));
    setAvailableSlots([]);
    if (!date) return;
    setSlotsLoading(true); setSectionError("time", "");
    try {
      const slots = await getEmployeeSlots(date);
      const detailed = await Promise.all((slots || []).map(async (slot) => {
        const detail = await getStaffSlotDetails(slot.id);
        const free = (detail.tables || []).reduce((sum, table) => sum + Number(table.seats_free || 0), 0);
        const sameSlot = String(slot.id) === String(slotDetails?.id);
        return { ...slot, seatsAvailable: free + (sameSlot ? Number(booking.party_size) : 0) };
      }));
      // Keep full slots in the result too, so the UI can explain why a date
      // has no selectable times instead of presenting an empty dropdown.
      setAvailableSlots(detailed);
    } catch (error) {
      setSectionError("time", error.message || "Could not load available time slots.");
    } finally { setSlotsLoading(false); }
  }

  async function saveTime() {
    const selected = availableSlots.find((slot) => String(slot.id) === String(timeDraft.slotId));
    if (!selected) { setSectionError("time", "Choose a time slot with enough available seats."); return; }
    setSavingSection("time"); setSectionError("time", ""); setSectionMessage("time", "");
    try {
      await updateStaffBooking(booking.id, { date: selected.date, time: selected.time || selected.start });
      void navigate(`/staff/change-booking/${booking.id}?slotId=${selected.id}`, { replace: true });
      setEditing((current) => ({ ...current, time: false }));
    } catch (error) {
      setSectionError("time", error.message || "Could not move this reservation.");
    } finally { setSavingSection(""); }
  }

  function discardDetails() {
    setDetailsDraft({ partySize: Number(booking.party_size), requirements: normaliseRequirements(booking.requirements) });
    setSectionError("details", ""); setSectionMessage("details", "");
    setEditing((current) => ({ ...current, details: false }));
  }
  function discardTables() {
    setTableDraft(buildGuestAssignments(booking)); setDraggedGuest(null); draggedGuestRef.current = null;
    setSectionError("tables", ""); setSectionMessage("tables", "");
    setEditing((current) => ({ ...current, tables: false }));
  }
  function discardTime() {
    setTimeDraft({ date: hutDateTime(slotDetails.start_time).date, slotId: String(slotDetails.id) });
    setAvailableSlots([]); setSectionError("time", ""); setSectionMessage("time", "");
    setEditing((current) => ({ ...current, time: false }));
  }
  function updateRequirement(index, changes) {
    setDetailsDraft((current) => ({
      ...current,
      requirements: current.requirements.map((item, i) => i === index ? { ...item, ...changes } : item),
    }));
  }
  function moveGuest(guestId, targetTableId) {
    if (!editing.tables || !guestId) return;
    const guest = tableDraft.find((item) => item.id === guestId);
    if (!guest || String(guest.tableId) === String(targetTableId)) return;
    const target = tableCards.find((table) => String(table.id) === String(targetTableId));
    const targetCount = tableDraft.filter((item) => String(item.tableId) === String(targetTableId)).length;
    if (!target || targetCount >= target.availableToThisBooking) {
      setSectionError("tables", `Table ${target?.number ?? targetTableId} is at capacity.`);
      return;
    }
    setSectionError("tables", "");
    setTableDraft((current) => current.map((item) => item.id === guestId ? { ...item, tableId: targetTableId } : item));
  }

  function beginGuestDrag(guestId, event) {
    if (!editing.tables) return;
    draggedGuestRef.current = guestId;
    setDraggedGuest(guestId);
    // setData is required by some browsers (notably Firefox) to start a native
    // HTML drag operation reliably.
    if (event?.dataTransfer) {
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", guestId);
    }
  }

  function dropGuestOnTable(tableId, event) {
    if (!editing.tables) return;
    event.preventDefault();
    const guestId = draggedGuestRef.current || event.dataTransfer?.getData("text/plain");
    if (guestId) moveGuest(guestId, tableId);
    draggedGuestRef.current = null;
    setDraggedGuest(null);
  }

  function clearGuestDrag() {
    draggedGuestRef.current = null;
    setDraggedGuest(null);
  }

  // Resolve the drop target from the pointer coordinates. This is more robust
  // than relying on pointerup bubbling to the hovered card, especially on touch
  // devices where browsers may use implicit pointer capture.
  useEffect(() => {
    if (!editing.tables) return undefined;
    const handlePointerUp = (event) => {
      const guestId = draggedGuestRef.current;
      if (!guestId) return;
      const element = document.elementFromPoint(event.clientX, event.clientY);
      const dropTarget = element?.closest?.("[data-table-drop-id]");
      if (dropTarget) moveGuest(guestId, dropTarget.dataset.tableDropId);
      clearGuestDrag();
    };
    const handlePointerCancel = () => clearGuestDrag();
    window.addEventListener("pointerup", handlePointerUp);
    window.addEventListener("pointercancel", handlePointerCancel);
    return () => {
      window.removeEventListener("pointerup", handlePointerUp);
      window.removeEventListener("pointercancel", handlePointerCancel);
    };
  }, [editing.tables, tableCards, tableDraft]);

  if (loading) return <div className="au-page"><NavBar /><main className="cb-main"><p className="cb-state">Loading reservation…</p></main></div>;
  if (pageError || !booking || !slotDetails) return (
    <div className="au-page"><NavBar /><main className="cb-main"><div className="cb-alert" role="alert">{pageError || "Reservation not found."}</div><Link className="au-btn au-btn--ghost" to="/staff/slots">Back to slots</Link></main></div>
  );

  const currentDate = hutDateTime(slotDetails.start_time);
  const currentEnd = hutDateTime(slotDetails.end_time);
  const tabItems = [
    { id: "review", label: "Booking review", number: "01" },
    { id: "tables", label: "Assigned tables", number: "02" },
    { id: "time", label: "Move timeslot", number: "03" },
  ];

  return (
    <div className="au-page">
      <NavBar />
      <main className="cb-main">
        <header className="cb-header">
          <div><span className="au-eyebrow">Staff · Reservation management</span><h1>Change reservation</h1><p>Booking #{booking.id} · {booking.hiker_name} {booking.hiker_surname}</p></div>
          <Link className="au-btn au-btn--ghost" to={`/staff/slots/${slotId}/bookings`}>Back to bookings</Link>
        </header>

        <nav className="cb-tabs" role="tablist" aria-label="Reservation sections">
          {tabItems.map((tab) => (
            <button key={tab.id} type="button" role="tab" id={`cb-tab-${tab.id}`} aria-controls={`cb-panel-${tab.id}`} aria-selected={activeTab === tab.id} className={`cb-tab${activeTab === tab.id ? " is-active" : ""}`} onClick={() => setActiveTab(tab.id)}>
              <span>{tab.number}</span>{tab.label}
            </button>
          ))}
        </nav>

        {activeTab === "review" && (
          <section className="cb-card cb-tab-panel" id="cb-panel-review" role="tabpanel" aria-labelledby="cb-tab-review">
            <div className="cb-card-heading">
              <div><span className="cb-kicker">RESERVATION</span><h2>Booking #{booking.id}</h2><p className="cb-hiker-name">Hiker · {booking.hiker_name} {booking.hiker_surname}</p></div>
              {!editing.details && <button type="button" className="au-btn au-btn--ghost" onClick={() => startEditing("details")}>Edit booking</button>}
            </div>
            <div className="cb-overview-grid cb-overview-grid--review">
              <div><span>Date</span><strong>{displayDate(currentDate.date)}</strong></div>
              <div><span>Start time</span><strong>{currentDate.time}</strong></div>
              <div><span>End time</span><strong>{currentEnd.time}</strong></div>
              <div><span>Party size</span>{editing.details ? <input className="cb-inline-number" aria-label="Party size" type="number" min="1" max="100" value={detailsDraft.partySize} onChange={(event) => setDetailsDraft((current) => ({ ...current, partySize: event.target.value }))} /> : <strong>{booking.party_size} {Number(booking.party_size) === 1 ? "guest" : "guests"}</strong>}</div>
            </div>
            <div className="cb-requirements-section">
              <div className="cb-requirements-title"><h3>Special requirements</h3>{editing.details && <button type="button" className="cb-text-button" onClick={() => setDetailsDraft((current) => ({ ...current, requirements: [...current.requirements, emptyRequirement()] }))}>+ Add a requirement</button>}</div>
              {editing.details ? (
                detailsDraft.requirements.length === 0 ? <p className="cb-muted">No special requirements. Add one if needed.</p> : detailsDraft.requirements.map((item, index) => {
                  const otherPeople = requirementPeople - (Number(item.people) || 0);
                  const maxPeople = Math.max(1, Number(detailsDraft.partySize || 1) - otherPeople);
                  return (
                    <article className="cb-requirement cb-requirement--edit" key={index}>
                      <div className="cb-requirement-top"><strong>Requirement {index + 1}</strong><button type="button" className="cb-remove" onClick={() => setDetailsDraft((current) => ({ ...current, requirements: current.requirements.filter((_, i) => i !== index) }))}>Remove</button></div>
                      <label className="cb-requirement-people">Number of people<input type="number" min="1" max={maxPeople} step="1" value={item.people} onChange={(event) => updateRequirement(index, { people: event.target.value === "" ? "" : Math.min(Math.max(Number(event.target.value), 1), maxPeople) })} /></label>
                      <div className="cb-requirement-kind" role="radiogroup" aria-label={`Requirement type ${index + 1}`}>
                        <label className={!item.allergies ? "is-selected" : ""}><input type="radio" name={`cb-kind-${index}`} checked={!item.allergies} onChange={() => updateRequirement(index, { allergies: false })} /><span>Dietary</span></label>
                        <label className={item.allergies ? "is-selected is-allergy" : ""}><input type="radio" name={`cb-kind-${index}`} checked={item.allergies} onChange={() => updateRequirement(index, { allergies: true })} /><span>Allergy</span></label>
                      </div>
                      <label className="cb-requirement-description">Description<textarea rows="3" maxLength="500" value={item.description} onChange={(event) => updateRequirement(index, { description: event.target.value })} placeholder={item.allergies ? "E.g. peanuts, shellfish, gluten" : "E.g. vegetarian, vegan, no pork"} /></label>
                    </article>
                  );
                })
              ) : (
                booking.requirements?.length ? <div className="cb-requirement-read-list">{normaliseRequirements(booking.requirements).map((item, index) => (
                  <article className="cb-requirement-read" key={index}><div><strong>Requirement {index + 1}</strong><p>{item.people} {item.people === 1 ? "person" : "people"} — {item.description}</p></div><span className={`cb-requirement-badge${item.allergies ? " is-allergy" : ""}`}>{item.allergies ? "Allergy flagged" : "Dietary requirement"}</span></article>
                ))}</div> : <p className="cb-muted">No special requirements recorded.</p>
              )}
            </div>
            {editing.details && <p className="cb-requirement-count">{requirementPeople} of {Number(detailsDraft.partySize) || 0} guests covered by requirements.</p>}
            {errors.details && <p className="cb-feedback cb-feedback--error" role="alert">{errors.details}</p>}
            {messages.details && <output className="cb-feedback cb-feedback--success">{messages.details}</output>}
            {editing.details && <div className="cb-actions"><button type="button" className="au-btn au-btn--ghost" onClick={discardDetails} disabled={savingSection === "details"}>Cancel</button><button type="button" className="au-btn au-btn--primary" onClick={saveDetails} disabled={!detailsChanged || savingSection === "details"}>{savingSection === "details" ? "Saving…" : "Save changes"}</button></div>}
          </section>
        )}

        {activeTab === "tables" && (
          <section className="cb-card cb-tab-panel" id="cb-panel-tables" role="tabpanel" aria-labelledby="cb-tab-tables">
            <div className="cb-card-heading"><div><span className="cb-kicker">TABLE ASSIGNMENTS</span><h2>Assigned tables</h2><p>{editing.tables ? "Drag and drop guests between tables, then save or cancel your changes." : "Review which guests are seated at each table."}</p></div>{!editing.tables && <button type="button" className="au-btn au-btn--ghost" onClick={() => startEditing("tables")}>Edit tables</button>}</div>
            <div className="cb-table-grid">
              {tableCards.map((table) => {
                const guests = tableDraft.filter((guest) => String(guest.tableId) === String(table.id));
                // Reflect the unsaved drag-and-drop draft immediately. Other
                // bookings remain fixed; only this reservation's seat count moves.
                const otherBookingsBooked = Math.max(0, table.occupied - table.currentBookingSeats);
                const displayedBooked = otherBookingsBooked + guests.length;
                const displayedFree = Math.max(0, table.capacity - displayedBooked);
                const occupiedPercent = table.capacity > 0 ? Math.min(100, (displayedBooked / table.capacity) * 100) : 0;
                return <article
                  className={`cb-table${editing.tables ? " is-editing" : ""}${editing.tables && draggedGuest ? " is-drop-ready" : ""}`}
                  key={table.id}
                  data-table-drop-id={table.id}
                  onDragOver={(event) => { if (editing.tables) { event.preventDefault(); if (event.dataTransfer) event.dataTransfer.dropEffect = "move"; } }}
                  onDrop={(event) => dropGuestOnTable(table.id, event)}
                >
                  <div className="cb-table-head"><div><strong>Table {table.number}</strong>{table.location && <span>{table.location}</span>}</div></div>
                  <div className="cb-table-capacity" aria-label={`${displayedBooked} of ${table.capacity} seats occupied; ${displayedFree} free`}>
                    <div className="cb-table-bar"><span style={{ width: `${occupiedPercent}%` }} /></div>
                    <div className="cb-capacity-labels"><span>{displayedBooked} / {table.capacity} seats booked</span><span>{displayedFree} free</span></div>
                  </div>
                  <div className="cb-guests" aria-label={`Guests assigned to table ${table.number}`}>
                    {guests.map((guest) => <div
                      key={guest.id}
                      className={`cb-guest${editing.tables ? " is-draggable" : ""}${draggedGuest === guest.id ? " is-dragging" : ""}`}
                      draggable={false}
                      onPointerDown={(event) => {
                        if (!editing.tables) return;
                        // Track the pointer from press to release. Unlike native
                        // drag-and-drop this also works consistently on touchscreens.
                        event.preventDefault();
                        beginGuestDrag(guest.id);
                      }}
                    >{guest.label}{editing.tables && <span aria-hidden="true">⠿</span>}</div>)}
                    {guests.length === 0 && <span className="cb-muted">No guests assigned</span>}
                  </div>
                </article>;
              })}
            </div>
            {errors.tables && <p className="cb-feedback cb-feedback--error" role="alert">{errors.tables}</p>}
            {messages.tables && <output className="cb-feedback cb-feedback--success">{messages.tables}</output>}
            {editing.tables && <div className="cb-actions"><button type="button" className="au-btn au-btn--ghost" onClick={discardTables} disabled={savingSection === "tables"}>Cancel</button><button type="button" className="au-btn au-btn--primary" onClick={saveTables} disabled={!tableChanged || savingSection === "tables"}>{savingSection === "tables" ? "Saving…" : "Save changes"}</button></div>}
          </section>
        )}

        {activeTab === "time" && (
          <section className="cb-card cb-tab-panel" id="cb-panel-time" role="tabpanel" aria-labelledby="cb-tab-time">
            <div className="cb-card-heading"><div><span className="cb-kicker">RESERVATION TIME</span><h2>Move booking to another timeslot</h2><p>{editing.time ? "Select a date and an available slot with enough seats for this party." : "The reservation currently belongs to this date and timeslot."}</p></div>{!editing.time && <button type="button" className="au-btn au-btn--ghost" onClick={() => startEditing("time")}>Edit timeslot</button>}</div>
            {!editing.time ? <div className="cb-time-summary"><div><span>Current date</span><strong>{displayDate(currentDate.date)}</strong></div><div><span>Current timeslot</span><strong>{currentDate.time} – {currentEnd.time}</strong></div><div><span>Party size</span><strong>{booking.party_size} guests</strong></div></div> : (
              <>
                <div className="cb-time-comparison">
                  <div className="cb-time-summary cb-time-summary--current">
                    <div><span>Current timeslot</span><strong>{displayDate(currentDate.date)}</strong><strong>{currentDate.time} – {currentEnd.time}</strong></div>
                  </div>
                  <div className="cb-time-arrow" aria-hidden="true">→</div>
                  <div className="cb-time-summary cb-time-summary--new">
                    <div><span>New timeslot</span><strong>{timeDraft.date ? displayDate(timeDraft.date) : "Select a date"}</strong><strong>{selectedNewSlot ? `${selectedNewSlot.start} – ${selectedNewSlot.end}` : "Select a timeslot"}</strong></div>
                  </div>
                </div>
                <div className="cb-time-fields">
                  <div className="cb-field"><label htmlFor="cb-date">New date</label><input id="cb-date" type="date" min={new Date().toISOString().slice(0, 10)} value={timeDraft.date} onChange={(event) => loadSlotsForDate(event.target.value)} /></div>
                  <div className="cb-field"><label htmlFor="cb-slot">New timeslot</label><select id="cb-slot" value={timeDraft.slotId} onChange={(event) => setTimeDraft((current) => ({ ...current, slotId: event.target.value }))} disabled={!availableSlots.length || slotsLoading}><option value="">{slotsLoading ? "Loading slots…" : "Choose a timeslot"}</option>{availableSlots.map((slot) => {
                    const enoughSeats = Number(slot.seatsAvailable) >= Number(booking.party_size);
                    return <option key={slot.id} value={slot.id} disabled={!enoughSeats}>{slot.start} – {slot.end} · {slot.seatsAvailable} seats available{!enoughSeats ? " (not enough capacity)" : ""}</option>;
                  })}</select></div>
                </div>
                {(slotsLoading || (!slotsLoading && timeDraft.date && (!hasTimeslotsForDate || !hasSuitableTimeslot))) && (
                  <div className="cb-time-availability" aria-live="polite">
                    {slotsLoading && <p className="cb-muted">Checking capacity…</p>}
                    {!slotsLoading && timeDraft.date && !hasTimeslotsForDate && <output className="cb-feedback cb-feedback--info">There are no timeslots scheduled for this date. Please choose another date.</output>}
                    {!slotsLoading && hasTimeslotsForDate && !hasSuitableTimeslot && <output className="cb-feedback cb-feedback--info">All timeslots on this date are full or do not have enough available seats for this party ({booking.party_size} guests). Please choose another date.</output>}
                  </div>
                )}
              </>
            )}
            {errors.time && <p className="cb-feedback cb-feedback--error" role="alert">{errors.time}</p>}
            {messages.time && <output className="cb-feedback cb-feedback--success">{messages.time}</output>}
            {editing.time && <div className="cb-actions"><button type="button" className="au-btn au-btn--ghost" onClick={discardTime} disabled={savingSection === "time"}>Cancel</button><button type="button" className="au-btn au-btn--primary" onClick={saveTime} disabled={!timeChanged || !timeDraft.slotId || !selectedNewSlot || Number(selectedNewSlot.seatsAvailable) < Number(booking.party_size) || savingSection === "time"}>{savingSection === "time" ? "Saving…" : "Save changes"}</button></div>}
          </section>
        )}
      </main>
    </div>
  );
}
