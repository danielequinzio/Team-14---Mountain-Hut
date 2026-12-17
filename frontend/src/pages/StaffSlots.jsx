import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import NavBar from "../components/NavBar";
import MenuText from "../components/MenuText";
import SlotMenuField, { EMPTY_MENU_CHOICE } from "../components/SlotMenuField";
import { getMenus, removeSlotMenu, setSlotMenu } from "../api";
import { getSlot, listSlots, listTables } from "../staff/slotsApi";
import {
  addDays,
  formatLongDay,
  formatTimeRange,
  hutDay,
  isValidDay,
  occupancyStatus,
  percentBooked,
  summariseSlot,
  todayInHut,
} from "../staff/slotUtils";
import { menuRequest } from "../staff/menuFormat";
import "../auth/auth.css";
import "../staff/staff.css";

// Staff page (employee and warden): the slots of one day and how many seats
// each one has. It is read-only: slots and tables are created elsewhere.
export default function StaffSlots() {
  const navigate = useNavigate();
  const [day, setDay] = useState(null); // "YYYY-MM-DD", null until the first load
  const [slots, setSlots] = useState([]);
  const [status, setStatus] = useState("loading"); // loading | ready | error
  const [error, setError] = useState(null);
  const tablesRef = useRef(null); // Map(table id -> { number, location })
  const requestId = useRef(0); // ignores answers that arrive after a newer request

  useEffect(() => {
    document.title = "Slots · Mountain Hut";
  }, []);

  // First visit: open on the first upcoming day that has slots (today if none).
  useEffect(() => {
    let cancelled = false;
    const today = todayInHut();
    listSlots({ fromDate: today })
      .then((upcoming) => {
        if (cancelled) return;
        const days = upcoming.map((slot) => hutDay(slot.start_time)).sort((a, b) => a.localeCompare(b));
        setDay(days[0] ?? today);
      })
      .catch(() => {
        // the day load below shows the real error with a retry button
        if (!cancelled) setDay(today);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const loadDay = useCallback(async (targetDay) => {
    const id = ++requestId.current;
    setStatus("loading");
    setError(null);

    try {
      const [daySlots, tableList] = await Promise.all([
        listSlots({ date: targetDay }),
        tablesRef.current ? Promise.resolve(null) : listTables().catch(() => []),
      ]);

      if (tableList) {
        tablesRef.current = new Map(tableList.map((table) => [table.id, table]));
      }

      const details = await Promise.allSettled(daySlots.map((slot) => getSlot(slot.id)));

      if (id !== requestId.current) return; // a newer request replaced this one

      setSlots(
        details.map((result, index) =>
          result.status === "fulfilled"
            ? summariseSlot(result.value, tablesRef.current)
            : { id: daySlots[index].id, failed: true, start: daySlots[index].start_time, end: daySlots[index].end_time }
        )
      );
      setStatus("ready");
    } catch (caught) {
      if (id !== requestId.current) return;
      setError(caught);
      setStatus("error");
    }
  }, []);

  useEffect(() => {
    if (day) loadDay(day);
  }, [day, loadDay]);

  // a slot's menu was saved or removed: show it without loading the whole day again
  function changeSlotMenu(slotId, menu) {
    setSlots((current) => current.map((slot) => (slot.id === slotId ? { ...slot, menu } : slot)));
  }

  // The saved menus (GET /menus), shared by every slot card. Loaded the first time
  // someone adds or edits a menu, not on every page visit.
  const [menus, setMenus] = useState({ status: "idle", list: [], error: "" });

  const loadMenus = useCallback(() => {
    setMenus((current) => ({ ...current, status: "loading", error: "" }));
    getMenus()
      .then((list) => setMenus({ status: "ready", list: list || [], error: "" }))
      .catch((caught) =>
        setMenus({ status: "error", list: [], error: caught?.message || "The saved menus could not be loaded." }),
      );
  }, []);

  const ensureMenus = useCallback(() => {
    if (menus.status === "idle" || menus.status === "error") loadMenus();
  }, [menus.status, loadMenus]);

  const menuSource = { menus, loadMenus, ensureMenus };

  function changeDay(next) {
    if (next && isValidDay(next)) setDay(next);
  }

  const loaded = slots.filter((slot) => !slot.failed);
  const totals = loaded.reduce(
    (sum, slot) => ({
      booked: sum.booked + slot.booked,
      free: sum.free + slot.free,
      capacity: sum.capacity + slot.capacity,
    }),
    { booked: 0, free: 0, capacity: 0 }
  );

  return (
    <div className="au-page">
      <NavBar />

      <main className="st-main">
        <header className="st-header">
          <div>
            <span className="au-eyebrow">Staff</span>
            <h1>Slots and capacity</h1>
            <p className="st-lead">
              The time slots of the hut and how many seats are booked in each one.
            </p>
          </div>

          <div className="st-controls" role="group" aria-label="Choose the day">
            <button
              type="button"
              className="au-btn au-btn--ghost"
              onClick={() => day && changeDay(addDays(day, -1))}
              disabled={!day}
              aria-label="Previous day"
            >
              ‹
            </button>
            <label className="st-date">
              <span className="st-sr-only">Date</span>
              <input
                type="date"
                value={day ?? ""}
                onChange={(event) => changeDay(event.target.value)}
                disabled={!day}
              />
            </label>
            <button
              type="button"
              className="au-btn au-btn--ghost"
              onClick={() => day && changeDay(addDays(day, 1))}
              disabled={!day}
              aria-label="Next day"
            >
              ›
            </button>
            <button
              type="button"
              className="au-btn au-btn--ghost"
              onClick={() => changeDay(todayInHut())}
            >
              Today
            </button>
            <button
              type="button"
              className="au-btn au-btn--ghost"
              onClick={() => day && loadDay(day)}
              disabled={!day || status === "loading"}
            >
              Refresh
            </button>
            <Link to="/staff/reserve" className="au-btn au-btn--ghost">
              Reserve for hiker
            </Link>
            <Link to="/staff/repeat-schedule" className="au-btn au-btn--ghost">
              Repeat schedule
            </Link>
            <Link to="/staff/define-slot" className="au-btn au-btn--primary">
              Define slot
            </Link>
          </div>
        </header>

        {day && <h2 className="st-day">{formatLongDay(day)}</h2>}

        {status === "loading" && (
          <p className="st-state" role="status">
            Loading slots…
          </p>
        )}

        {status === "error" && (
          <div className="st-state st-state--error" role="alert">
            <p>
              {error?.status === 401 ? (
                <>
                  Your session has expired. <Link to="/login" state={{ from: "/staff/slots" }}>Log in again</Link>.
                </>
              ) : (
                error?.message || "Something went wrong while loading the slots."
              )}
            </p>
            {error?.status !== 401 && (
              <button type="button" className="au-btn au-btn--ghost" onClick={() => loadDay(day)}>
                Try again
              </button>
            )}
          </div>
        )}

        {status === "ready" && slots.length === 0 && (
          <div className="st-state">
            <p>
              <strong>No slots on this day.</strong>
            </p>
            <p>Pick another date to see the slots that have been defined.</p>
          </div>
        )}

        {status === "ready" && slots.length > 0 && (
          <>
            <dl className="st-summary" aria-label="Totals for the day">
              <div>
                <dt>Slots</dt>
                <dd>{slots.length}</dd>
              </div>
              <div>
                <dt>Seats booked</dt>
                <dd>{totals.booked}</dd>
              </div>
              <div>
                <dt>Seats free</dt>
                <dd>{totals.free}</dd>
              </div>
              <div>
                <dt>Total seats</dt>
                <dd>{totals.capacity}</dd>
              </div>
            </dl>

            <ul className="st-slots">
              {slots.map((slot) => (
                <SlotCard key={slot.id} slot={slot} onMenuChange={changeSlotMenu} menuSource={menuSource} onShowBookings={() => navigate(`/staff/slots/${slot.id}/bookings`)} />
              ))}
            </ul>
          </>
        )}
      </main>
    </div>
  );
}

function SlotCard({ slot, onMenuChange, menuSource, onShowBookings }) {
  const [open, setOpen] = useState(false);
  const panelId = `st-tables-${slot.id}`;

  if (slot.failed) {
    return (
      <li className="st-slot">
        <div className="st-slot-head">
          <h3 className="st-time">{formatTimeRange(slot.start, slot.end)}</h3>
          <span className="st-badge st-badge--muted">Unavailable</span>
        </div>
        <p className="st-hint">The tables of this slot could not be loaded. Use Refresh to try again.</p>
      </li>
    );
  }

  const state = occupancyStatus(slot);
  const percent = percentBooked(slot);

  return (
    <li className="st-slot">
      <div className="st-slot-head">
        <div>
          <h3 className="st-time">{formatTimeRange(slot.start, slot.end)}</h3>
          <p className="st-meta">
            {slot.tables.length} {slot.tables.length === 1 ? "table" : "tables"} · {slot.capacity} seats
          </p>
        </div>
        <span className={`st-badge st-badge--${state.tone}`}>{state.label}</span>
      </div>

      <div
        className="st-bar"
        role="img"
        aria-label={`${slot.booked} of ${slot.capacity} seats booked`}
      >
        <span style={{ width: `${percent}%` }} />
      </div>

      <dl className="st-figures">
        <div>
          <dt>Booked</dt>
          <dd>{slot.booked}</dd>
        </div>
        <div>
          <dt>Free</dt>
          <dd>{slot.free}</dd>
        </div>
        <div>
          <dt>Capacity</dt>
          <dd>{slot.capacity}</dd>
        </div>
      </dl>

      {slot.tables.length === 0 ? (
        <p className="st-hint">No tables have been assigned to this slot yet.</p>
      ) : (
        <>
          <button
            type="button"
            className="st-toggle"
            aria-expanded={open}
            aria-controls={panelId}
            onClick={() => setOpen((current) => !current)}
          >
            {open ? "Hide details" : "Show details"}
          </button>

          <button type="button" className="st-toggle st-bookings-link" onClick={onShowBookings}>Show bookings</button>

          {open && (
            <ul className="st-tables" id={panelId}>
              {slot.tables.map((table) => (
                <li key={table.key} className="st-table">
                  <div>
                    <strong>{table.number !== null ? `Table ${table.number}` : "Table"}</strong>
                    {table.location && <span>{table.location}</span>}
                  </div>
                  <div className="st-table-seats">
                    <span className="st-seat-bar" aria-hidden="true">
                      <span style={{ width: `${percentBooked(table)}%` }} />
                    </span>
                    <span>
                      {table.booked} / {table.capacity} booked
                    </span>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </>
      )}

      {(open || slot.tables.length === 0) && (
        <SlotMenu slot={slot} onMenuChange={onMenuChange} menuSource={menuSource} />
      )}
    </li>
  );
}

// The menu of one slot. Staff can add, change or remove it until the slot starts;
// after that it stays as it was. Changing it only changes this slot.
// While editing, staff can pick a saved menu or write a new one (the same field
// as the "Define slot" form).
function SlotMenu({ slot, onMenuChange, menuSource }) {
  const { menus, loadMenus, ensureMenus } = menuSource;
  const [mode, setMode] = useState("view"); // view | edit | confirmRemove
  const [choice, setChoice] = useState(EMPTY_MENU_CHOICE);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null); // { tone: "error" | "ok", text }
  const canChange = new Date(slot.start).getTime() > Date.now();

  // "Use a saved menu" opened before the list arrived: select the first one once it does
  useEffect(() => {
    if (mode === "edit" && choice.mode === "saved" && !choice.sourceMenuId && menus.list.length > 0) {
      setChoice((current) => ({ ...current, sourceMenuId: menus.list[0].id }));
    }
  }, [mode, choice.mode, choice.sourceMenuId, menus.list]);

  function startEdit() {
    ensureMenus();
    // a slot with a menu starts from its text; a slot without one starts from the saved menus
    setChoice(
      slot.menu
        ? { ...EMPTY_MENU_CHOICE, mode: "new", text: slot.menu }
        : { ...EMPTY_MENU_CHOICE, mode: "saved", sourceMenuId: menus.list[0]?.id ?? "" },
    );
    setMessage(null);
    setMode("edit");
  }

  function cancel() {
    setMode("view");
    setMessage(null);
  }

  async function save() {
    const request = menuRequest(choice);
    if (request.error) {
      setMessage({ tone: "error", text: request.error });
      return;
    }
    setBusy(true);
    setMessage(null);
    try {
      const saved = await setSlotMenu(slot.id, request.payload);
      const chosen = menus.list.find((menu) => String(menu.id) === String(choice.sourceMenuId));
      const shown = choice.mode === "saved" ? chosen?.text_menu : choice.text.trim();
      onMenuChange(slot.id, saved?.text_menu ?? shown ?? null);
      // a menu saved as reusable must appear in the list of the other cards too
      if (request.payload.predefined) loadMenus();
      setMode("view");
      setMessage({ tone: "ok", text: "Menu saved for this slot." });
    } catch (caught) {
      setMessage({ tone: "error", text: caught?.message || "The menu could not be saved. Try again." });
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    setBusy(true);
    setMessage(null);
    try {
      await removeSlotMenu(slot.id);
      onMenuChange(slot.id, null);
      setMode("view");
      setMessage({ tone: "ok", text: "Menu removed from this slot." });
    } catch (caught) {
      setMode("view");
      setMessage({ tone: "error", text: caught?.message || "The menu could not be removed. Try again." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="me-slot-menu">
      <h4>Menu</h4>

      {mode === "edit" ? (
        <div className="me-slot-edit">
          <SlotMenuField
            idPrefix={`st-slot-menu-${slot.id}`}
            hideNone
            value={choice}
            onChange={setChoice}
            menus={menus}
            onReload={loadMenus}
            disabled={busy}
          />
          <p className="me-note">Only this slot changes. Other slots that use the same menu keep theirs.</p>
          <div className="me-slot-actions">
            <button type="button" className="me-btn me-btn--primary" onClick={save} disabled={busy}>
              {busy ? "Saving…" : "Save menu"}
            </button>
            <button type="button" className="me-btn me-btn--ghost" onClick={cancel} disabled={busy}>
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <>
          {slot.menu ? <MenuText text={slot.menu} /> : <p className="st-hint">No menu yet.</p>}

          {canChange && mode === "view" && (
            <div className="me-slot-actions">
              <button type="button" className="me-btn me-btn--ghost" onClick={startEdit} disabled={busy}>
                {slot.menu ? "Edit menu" : "Add menu"}
              </button>
              {slot.menu && (
                <button type="button" className="me-btn me-btn--danger" onClick={() => { setMessage(null); setMode("confirmRemove"); }} disabled={busy}>
                  Remove menu
                </button>
              )}
            </div>
          )}

          {canChange && mode === "confirmRemove" && (
            <div className="me-confirm" role="alertdialog" aria-label="Remove the menu from this slot">
              <p>Remove the menu from this slot? Hikers will no longer see it.</p>
              <div className="me-slot-actions">
                <button type="button" className="me-btn me-btn--danger" onClick={remove} disabled={busy}>
                  {busy ? "Removing…" : "Remove"}
                </button>
                <button type="button" className="me-btn me-btn--ghost" onClick={cancel} disabled={busy}>
                  Cancel
                </button>
              </div>
            </div>
          )}

          {!canChange && <p className="me-note me-slot-locked">Menus can't be changed once the slot has started.</p>}
        </>
      )}

      {message && (
        <p className={`me-note ${message.tone === "error" ? "me-note--error" : "me-note--ok"}`} role={message.tone === "error" ? "alert" : "status"}>
          {message.text}
        </p>
      )}
    </div>
  );
}
