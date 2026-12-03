import React from "react";
import MenuEditor from "./MenuEditor";
import MenuText from "./MenuText";
import { plainFirstLine } from "../staff/menuFormat";
import "./Menu.css";

// The "Menu" step of the slot form: no menu, a saved menu, or a new one.
//
//   value     { mode: "none" | "saved" | "new", sourceMenuId, baseMenuId, text, reusable }
//             sourceMenuId: the saved menu chosen in "Use a saved menu"
//             baseMenuId:   the saved menu a "Write a new menu" text started from, if any
//   onChange  gets the new value
//   menus     { status: "loading" | "ready" | "error", list: [{ id, text_menu, ... }], error }
//   onReload  loads the saved menus again
//
// The parent turns `value` into a request with menuRequest() (staff/menuFormat.js).
export const EMPTY_MENU_CHOICE = { mode: "none", sourceMenuId: "", baseMenuId: "", text: "", reusable: false };

export default function SlotMenuField({ value, onChange, menus, onReload, disabled = false }) {
  const selected = menus.list.find((menu) => String(menu.id) === String(value.sourceMenuId));

  function chooseMode(mode) {
    if (mode === value.mode) return;
    if (mode === "saved" && !selected) {
      // a menu is always selected, so the preview is never empty
      onChange({ ...value, mode, sourceMenuId: menus.list[0]?.id ?? "" });
    } else {
      onChange({ ...value, mode });
    }
  }

  function editSelected() {
    if (!selected) return;
    onChange({ ...value, mode: "new", baseMenuId: selected.id, text: selected.text_menu, reusable: false });
  }

  return (
    <div className="me-field">
      <fieldset className="me-modes" disabled={disabled}>
        <legend className="me-sr-only">Menu for this slot</legend>
        <ModeOption id="none" current={value.mode} onChoose={chooseMode} label="No menu" />
        <ModeOption id="saved" current={value.mode} onChoose={chooseMode} label="Use a saved menu" />
        <ModeOption id="new" current={value.mode} onChoose={chooseMode} label="Write a new menu" />
      </fieldset>

      {value.mode === "none" && (
        <p className="me-note">The slot will have no menu. You can add one later.</p>
      )}

      {value.mode === "saved" && (
        <SavedMenus
          menus={menus}
          selected={selected}
          sourceMenuId={value.sourceMenuId}
          onSelect={(id) => onChange({ ...value, sourceMenuId: id })}
          onEdit={editSelected}
          onReload={onReload}
          disabled={disabled}
        />
      )}

      {value.mode === "new" && (
        <>
          {value.baseMenuId && (
            <p className="me-note">
              Based on a saved menu. When you create the slot, this slot gets its own copy: the saved menu and the
              menus of other slots do not change.
            </p>
          )}
          <MenuEditor
            id="slot-menu-text"
            value={value.text}
            onChange={(text) => onChange({ ...value, text })}
            disabled={disabled}
          />
          <label className="me-check">
            <input
              type="checkbox"
              checked={value.reusable}
              disabled={disabled}
              onChange={(event) => onChange({ ...value, reusable: event.target.checked })}
            />
            Also save it in the list of saved menus, to reuse it for other slots
          </label>
        </>
      )}
    </div>
  );
}

function ModeOption({ id, current, onChoose, label }) {
  return (
    <label className={current === id ? "me-mode me-mode--on" : "me-mode"}>
      <input type="radio" name="slot-menu-mode" value={id} checked={current === id} onChange={() => onChoose(id)} />
      <span>{label}</span>
    </label>
  );
}

function SavedMenus({ menus, selected, sourceMenuId, onSelect, onEdit, onReload, disabled }) {
  if (menus.status === "loading") {
    return (
      <p className="me-note" role="status">
        Loading the saved menus…
      </p>
    );
  }

  if (menus.status === "error") {
    return (
      <p className="me-note me-note--error" role="alert">
        {menus.error || "The saved menus could not be loaded."}{" "}
        <button type="button" className="me-link" onClick={onReload}>
          Try again
        </button>
      </p>
    );
  }

  if (menus.list.length === 0) {
    return <p className="me-note">There are no saved menus yet. Write a new one and tick “Also save it”.</p>;
  }

  return (
    <div className="me-saved">
      <label className="me-label" htmlFor="slot-menu-saved">
        Saved menu
      </label>
      <select
        id="slot-menu-saved"
        className="me-select"
        value={sourceMenuId}
        disabled={disabled}
        onChange={(event) => onSelect(event.target.value)}
      >
        {menus.list.map((menu) => (
          <option key={menu.id} value={menu.id}>
            {plainFirstLine(menu.text_menu)}
          </option>
        ))}
      </select>

      {selected && (
        <div className="me-preview">
          <h3>Preview</h3>
          <MenuText text={selected.text_menu} />
        </div>
      )}

      <button type="button" className="me-btn me-btn--ghost" onClick={onEdit} disabled={disabled || !selected}>
        Edit for this slot
      </button>
    </div>
  );
}
