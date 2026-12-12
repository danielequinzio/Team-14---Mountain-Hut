import React, { useCallback, useEffect, useMemo, useState } from "react";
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

const emptyRequirement = () => ({ allergies: false, description: "" });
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

function normaliseRequirements(items) {
  return (Array.isArray(items) ? items : []).map((item) => ({
    allergies: Boolean(item.allergies),
    description: item.description ?? "",
  }));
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

  // Each section has independent draft state and independent save/discard actions.
  const [detailsDraft, setDetailsDraft] = useState({ partySize: 1, requirements: [] });
  const [tableDraft, setTableDraft] = useState([]);
  const [timeDraft, setTimeDraft] = useState({ date: "", slotId: "" });
  const [availableSlots, setAvailableSlots] = useState([]);
  const [slotsLoading, setSlotsLoading] = useState(false);

  const [savingSection, setSavingSection] = useState("");
  const [messages, setMessages] = useState({ details: "", tables: "", time: "" });
  const [errors, setErrors] = useState({ details: "", tables: "", time: "" });
  const [draggedGuest, setDraggedGuest] = useState(null);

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
        getStaffSlotBookings(slotId),
        getStaffSlotDetails(slotId),
        getHutTables(),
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
  useEffect(() => {
    if (slotDetails && booking) loadSlotsForDate(hutDateTime(slotDetails.start_time).date, true);
    // Initial slot options are loaded once for the current booking so another
    // timeslot on the same date can be selected without changing the date first.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slotDetails?.id, booking?.id]);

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
        availableToThisBooking: Number(item.seats_free || 0) + Number(currentBookingSeats),
      };
    }).sort((a, b) => Number(a.number) - Number(b.number));
  }, [slotDetails, physicalTables, booking]);

  const detailsChanged = useMemo(() => {
    if (!booking) return false;
    const original = normaliseRequirements(booking.requirements);
    return Number(detailsDraft.partySize) !== Number(booking.party_size)
      || JSON.stringify(detailsDraft.requirements) !== JSON.stringify(original);
  }, [booking, detailsDraft]);

  const tableChanged = useMemo(() => {
    if (!booking) return false;
    const current = buildGuestAssignments(booking).map((guest) => `${guest.id}:${guest.tableId}`).join("|");
    const draft = tableDraft.map((guest) => `${guest.id}:${guest.tableId}`).join("|");
    return current !== draft;
  }, [booking, tableDraft]);

  const timeChanged = useMemo(() => {
    if (!slotDetails) return false;
    return timeDraft.date !== hutDateTime(slotDetails.start_time).date
      || String(timeDraft.slotId) !== String(slotDetails.id);
  }, [slotDetails, timeDraft]);

  async function saveDetails() {
    setSavingSection("details");
    setErrors((current) => ({ ...current, details: "" }));
    setMessages((current) => ({ ...current, details: "" }));
    try {
      await updateStaffBooking(booking.id, {
        partySize: Number(detailsDraft.partySize),
        requirements: detailsDraft.requirements
          .filter((item) => item.description.trim())
          .map((item) => ({ ...item, description: item.description.trim() })),
      });
      setMessages((current) => ({ ...current, details: "Booking details saved." }));
      await loadBooking(); // party-size changes can cause the backend to reallocate tables
    } catch (error) {
      setErrors((current) => ({ ...current, details: error.message || "Could not save booking details." }));
    } finally {
      setSavingSection("");
    }
  }

  async function saveTables() {
    const counts = new Map();
    tableDraft.forEach((guest) => counts.set(guest.tableId, (counts.get(guest.tableId) || 0) + 1));
    const assignments = [...counts.entries()].map(([slotTableId, seatsBooked]) => ({
      slot_table_id: Number(slotTableId), seats_booked: seatsBooked,
    }));
    if (tableDraft.length !== Number(booking.party_size)) {
      setErrors((current) => ({ ...current, tables: "Every guest must be assigned to a table before saving." }));
      return;
    }
    for (const [tableId, count] of counts.entries()) {
      const table = tableCards.find((item) => String(item.id) === String(tableId));
      if (!table || count > table.availableToThisBooking) {
        setErrors((current) => ({ ...current, tables: `Table ${table?.number ?? tableId} does not have enough free seats.` }));
        return;
      }
    }
    setSavingSection("tables");
    setErrors((current) => ({ ...current, tables: "" }));
    setMessages((current) => ({ ...current, tables: "" }));
    try {
      await updateStaffBookingTables(booking.id, assignments);
      setMessages((current) => ({ ...current, tables: "Table assignments saved." }));
      await loadBooking();
    } catch (error) {
      setErrors((current) => ({ ...current, tables: error.message || "Could not save table assignments." }));
    } finally {
      setSavingSection("");
    }
  }

  async function loadSlotsForDate(date, keepCurrentSelection = false) {
    setTimeDraft((current) => ({ ...current, date, slotId: keepCurrentSelection ? current.slotId : "" }));
    setAvailableSlots([]);
    if (!date) return;
    setSlotsLoading(true);
    setErrors((current) => ({ ...current, time: "" }));
    try {
      const slots = await getEmployeeSlots(date);
      const detailed = await Promise.all((slots || []).map(async (slot) => {
        const detail = await getStaffSlotDetails(slot.id);
        const free = (detail.tables || []).reduce((sum, table) => sum + Number(table.seats_free || 0), 0);
        const sameSlot = String(slot.id) === String(slotDetails?.id);
        const seatsAvailable = free + (sameSlot ? Number(booking.party_size) : 0);
        return { ...slot, seatsAvailable, detail };
      }));
      setAvailableSlots(detailed.filter((slot) => slot.seatsAvailable >= Number(booking.party_size)));
    } catch (error) {
      setErrors((current) => ({ ...current, time: error.message || "Could not load available time slots." }));
    } finally {
      setSlotsLoading(false);
    }
  }

  async function saveTime() {
    const selected = availableSlots.find((slot) => String(slot.id) === String(timeDraft.slotId));
    if (!selected) {
      setErrors((current) => ({ ...current, time: "Choose a time slot with enough available seats." }));
      return;
    }
    setSavingSection("time");
    setErrors((current) => ({ ...current, time: "" }));
    setMessages((current) => ({ ...current, time: "" }));
    try {
      await updateStaffBooking(booking.id, { date: selected.date, time: selected.time || selected.start });
      setMessages((current) => ({ ...current, time: "Reservation moved to the new time slot." }));
      navigate(`/staff/slots/${selected.id}/bookings`, { replace: true });
    } catch (error) {
      setErrors((current) => ({ ...current, time: error.message || "Could not move this reservation." }));
    } finally {
      setSavingSection("");
    }
  }

  function moveGuest(guestId, targetTableId) {
    setTableDraft((current) => current.map((guest) => guest.id === guestId ? { ...guest, tableId: targetTableId } : guest));
  }

  function discardDetails() {
    setDetailsDraft({ partySize: Number(booking.party_size), requirements: normaliseRequirements(booking.requirements) });
    setErrors((current) => ({ ...current, details: "" }));
    setMessages((current) => ({ ...current, details: "" }));
  }
  function discardTables() {
    setTableDraft(buildGuestAssignments(booking));
    setErrors((current) => ({ ...current, tables: "" }));
    setMessages((current) => ({ ...current, tables: "" }));
  }
  function discardTime() {
    setTimeDraft({ date: hutDateTime(slotDetails.start_time).date, slotId: String(slotDetails.id) });
    setAvailableSlots([]);
    setErrors((current) => ({ ...current, time: "" }));
    setMessages((current) => ({ ...current, time: "" }));
  }

  if (loading) return <div className="au-page"><NavBar /><main className="cb-main"><p className="cb-state">Loading reservation…</p></main></div>;
  if (pageError || !booking || !slotDetails) return (
    <div className="au-page"><NavBar /><main className="cb-main">
      <div className="cb-alert" role="alert">{pageError || "Reservation not found."}</div>
      <Link className="au-btn au-btn--ghost" to="/staff/slots">Back to slots</Link>
    </main></div>
  );

  const assignedGuestCount = tableDraft.length;
  const requirements = detailsDraft.requirements;

  return (
    <div className="au-page">
      <NavBar />
      <main className="cb-main">
        <header className="cb-header">
          <div>
            <span className="au-eyebrow">Staff · Reservation management</span>
            <h1>Change reservation</h1>
            <p>Booking #{booking.id} · {booking.hiker_name} {booking.hiker_surname}</p>
          </div>
          <Link className="au-btn au-btn--ghost" to={`/staff/slots/${slotId}/bookings`}>Back to bookings</Link>
        </header>

        <section className="cb-card">
          <div className="cb-card-heading"><div><span className="cb-kicker">CURRENT RESERVATION</span><h2>Booking overview</h2></div><span className="cb-pill">{booking.party_size} {booking.party_size === 1 ? "guest" : "guests"}</span></div>
          <div className="cb-overview-grid">
            <div><span>Date</span><strong>{hutDateTime(slotDetails.start_time).date}</strong></div>
            <div><span>Time</span><strong>{hutDateTime(slotDetails.start_time).time} – {hutDateTime(slotDetails.end_time).time}</strong></div>
            <div><span>Hiker</span><strong>{booking.hiker_name} {booking.hiker_surname}</strong></div>
            <div><span>Booking ID</span><strong>#{booking.id}</strong></div>
          </div>
        </section>

        <section className="cb-card" aria-labelledby="cb-details-title">
          <div className="cb-card-heading"><div><span className="cb-kicker">SECTION 01</span><h2 id="cb-details-title">Change booking details</h2><p>Update the party size and dietary requirements or allergies.</p></div></div>
          <div className="cb-field cb-party-size"><label htmlFor="cb-party-size">Party size</label><input id="cb-party-size" type="number" min="1" max="100" value={detailsDraft.partySize} onChange={(event) => setDetailsDraft((current) => ({ ...current, partySize: event.target.value }))} /></div>
          <div className="cb-subheading"><h3>Dietary requirements and allergies</h3><button type="button" className="cb-text-button" onClick={() => setDetailsDraft((current) => ({ ...current, requirements: [...current.requirements, emptyRequirement()] }))}>+ Add requirement</button></div>
          {requirements.length === 0 ? <p className="cb-muted">No special requirements recorded.</p> : requirements.map((item, index) => (
            <div className="cb-requirement" key={index}>
              <div className="cb-requirement-top"><strong>Requirement {index + 1}</strong><button type="button" className="cb-remove" onClick={() => setDetailsDraft((current) => ({ ...current, requirements: current.requirements.filter((_, i) => i !== index) }))}>Remove</button></div>
              <label className="cb-check"><input type="checkbox" checked={item.allergies} onChange={(event) => setDetailsDraft((current) => ({ ...current, requirements: current.requirements.map((requirement, i) => i === index ? { ...requirement, allergies: event.target.checked } : requirement) }))} /> This is an allergy</label>
              <textarea rows="2" value={item.description} placeholder="Describe the dietary requirement or allergy" onChange={(event) => setDetailsDraft((current) => ({ ...current, requirements: current.requirements.map((requirement, i) => i === index ? { ...requirement, description: event.target.value } : requirement) }))} />
            </div>
          ))}
          {errors.details && <p className="cb-feedback cb-feedback--error" role="alert">{errors.details}</p>}
          {messages.details && <p className="cb-feedback cb-feedback--success" role="status">{messages.details}</p>}
          <div className="cb-actions"><button type="button" className="au-btn au-btn--ghost" onClick={discardDetails} disabled={!detailsChanged || savingSection === "details"}>Discard changes</button><button type="button" className="au-btn au-btn--primary" onClick={saveDetails} disabled={!detailsChanged || savingSection === "details" || Number(detailsDraft.partySize) < 1}>{savingSection === "details" ? "Saving…" : "Save details"}</button></div>
        </section>

        <section className="cb-card" aria-labelledby="cb-tables-title">
          <div className="cb-card-heading"><div><span className="cb-kicker">SECTION 02</span><h2 id="cb-tables-title">Change assigned tables</h2><p>Drag guests between tables. The number of guests assigned must match the party size.</p></div><span className="cb-pill">{assignedGuestCount} / {booking.party_size} assigned</span></div>
          <div className="cb-table-grid">
            {tableCards.map((table) => {
              const guests = tableDraft.filter((guest) => String(guest.tableId) === String(table.id));
              return <article className="cb-table" key={table.id} onDragOver={(event) => event.preventDefault()} onDrop={(event) => { event.preventDefault(); if (draggedGuest) moveGuest(draggedGuest, table.id); setDraggedGuest(null); }}>
                <div className="cb-table-head"><div><strong>Table {table.number}</strong>{table.location && <span>{table.location}</span>}</div><span>{guests.length} / {table.capacity}</span></div>
                <div className="cb-table-bar"><span style={{ width: `${table.capacity ? Math.min(100, guests.length / table.capacity * 100) : 0}%` }} /></div>
                <div className="cb-guests" aria-label={`Guests assigned to table ${table.number}`}>
                  {guests.map((guest) => <div key={guest.id} className="cb-guest" draggable onDragStart={() => setDraggedGuest(guest.id)} onDragEnd={() => setDraggedGuest(null)}>{guest.label}<span aria-hidden="true">⠿</span></div>)}
                  {guests.length === 0 && <span className="cb-muted">Drop guests here</span>}
                </div>
                <small>{table.availableToThisBooking} seats available to this booking</small>
              </article>;
            })}
          </div>
          {errors.tables && <p className="cb-feedback cb-feedback--error" role="alert">{errors.tables}</p>}
          {messages.tables && <p className="cb-feedback cb-feedback--success" role="status">{messages.tables}</p>}
          <div className="cb-actions"><button type="button" className="au-btn au-btn--ghost" onClick={discardTables} disabled={!tableChanged || savingSection === "tables"}>Discard changes</button><button type="button" className="au-btn au-btn--primary" onClick={saveTables} disabled={!tableChanged || savingSection === "tables"}>{savingSection === "tables" ? "Saving…" : "Save table assignments"}</button></div>
        </section>

        <section className="cb-card" aria-labelledby="cb-time-title">
          <div className="cb-card-heading"><div><span className="cb-kicker">SECTION 03</span><h2 id="cb-time-title">Move booking to another timeslot</h2><p>Choose a new date and a slot with enough free seats for this party.</p></div></div>
          <div className="cb-time-fields">
            <div className="cb-field"><label htmlFor="cb-date">New date</label><input id="cb-date" type="date" value={timeDraft.date} onChange={(event) => loadSlotsForDate(event.target.value)} /></div>
            <div className="cb-field"><label htmlFor="cb-slot">Available timeslot</label><select id="cb-slot" value={timeDraft.slotId} onChange={(event) => setTimeDraft((current) => ({ ...current, slotId: event.target.value }))} disabled={!availableSlots.length || slotsLoading}><option value="">{slotsLoading ? "Loading slots…" : "Choose a timeslot"}</option>{availableSlots.map((slot) => <option key={slot.id} value={slot.id}>{slot.start} – {slot.end} · {slot.seatsAvailable} seats available</option>)}</select></div>
          </div>
          {errors.time && <p className="cb-feedback cb-feedback--error" role="alert">{errors.time}</p>}
          {messages.time && <p className="cb-feedback cb-feedback--success" role="status">{messages.time}</p>}
          <div className="cb-actions"><button type="button" className="au-btn au-btn--ghost" onClick={discardTime} disabled={!timeChanged || savingSection === "time"}>Discard changes</button><button type="button" className="au-btn au-btn--primary" onClick={saveTime} disabled={!timeChanged || !timeDraft.slotId || savingSection === "time"}>{savingSection === "time" ? "Saving…" : "Save timeslot"}</button></div>
        </section>
      </main>
    </div>
  );
}
