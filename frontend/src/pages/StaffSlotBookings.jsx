import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import NavBar from "../components/NavBar";
import { getStaffSlotBookings, getStaffSlotDetails } from "../api";
import "../auth/auth.css";
import "./staff-change-booking.css";

function hutDateTime(value) {
  if (!value) return { date: "", time: "" };
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return { date: String(value).slice(0, 10), time: String(value).slice(11, 16) };
  const parts = new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Rome", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(parsed).reduce((result, part) => ({ ...result, [part.type]: part.value }), {});
  return { date: `${parts.year}-${parts.month}-${parts.day}`, time: `${parts.hour}:${parts.minute}` };
}

export default function StaffSlotBookings() {
  const { slotId } = useParams();
  const navigate = useNavigate();
  const [bookings, setBookings] = useState([]);
  const [slot, setSlot] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [items, detail] = await Promise.all([getStaffSlotBookings(slotId), getStaffSlotDetails(slotId)]);
      setBookings(items || []);
      setSlot(detail);
    } catch (caught) {
      setError(caught.message || "Could not load the bookings for this slot.");
    } finally {
      setLoading(false);
    }
  }, [slotId]);

  useEffect(() => { load(); }, [load]);

  return <div className="au-page"><NavBar /><main className="cb-main">
    <header className="cb-header"><div><span className="au-eyebrow">Staff · Slot bookings</span><h1>Bookings for this timeslot</h1><p>{slot ? `${hutDateTime(slot.start_time).date} · ${hutDateTime(slot.start_time).time} – ${hutDateTime(slot.end_time).time}` : `Slot #${slotId}`}</p></div><Link to="/staff/slots" className="au-btn au-btn--ghost">Back to slots</Link></header>
    {loading ? <p className="cb-state">Loading bookings…</p> : error ? <div className="cb-alert" role="alert">{error}<button type="button" className="au-btn au-btn--ghost" onClick={load}>Try again</button></div> : bookings.length === 0 ? <section className="cb-card cb-empty"><h2>No bookings in this timeslot</h2><p>Reservations for this slot will appear here.</p></section> : <section className="cb-booking-list">
      <div className="cb-list-heading"><h2>{bookings.length} {bookings.length === 1 ? "reservation" : "reservations"}</h2><span>{bookings.reduce((sum, item) => sum + Number(item.party_size || 0), 0)} seats booked</span></div>
      {bookings.map((booking) => <article className="cb-booking-row" key={booking.id}>
        <div><span className="cb-kicker">BOOKING #{booking.id}</span><h3>{booking.hiker_name} {booking.hiker_surname}</h3><p>{booking.party_size} {booking.party_size === 1 ? "guest" : "guests"} · Tables {(booking.tables || []).map((table) => `#${table.number}`).join(", ") || "Not assigned"}</p>
          {(booking.requirements || []).length > 0 && <div className="cb-tag-list">{booking.requirements.map((item, index) => <span className={item.allergies ? "cb-tag cb-tag--allergy" : "cb-tag"} key={index}>{item.allergies ? "Allergy" : "Dietary"}: {item.description}</span>)}</div>}
        </div><button type="button" className="au-btn au-btn--primary" onClick={() => navigate(`/staff/change-booking/${booking.id}?slotId=${slotId}`)}>Change booking</button>
      </article>)}
    </section>}
  </main></div>;
}
