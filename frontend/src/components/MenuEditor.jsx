import React, { useLayoutEffect, useRef } from "react";
import MenuText from "./MenuText";
import { indentItem, MENU_MAX_LENGTH, toggleList, toggleWrap } from "../staff/menuFormat";
import "./Menu.css";

// A text box for a menu, with a toolbar for bold, italic, list items and sub-items,
// and a live preview of the result. The text is kept by the parent:
//
//   <MenuEditor id="menu" value={text} onChange={setText} />
//
// `id` is needed so the label, the box and the help text belong together.
export default function MenuEditor({
  id,
  value,
  onChange,
  label = "Menu text",
  maxLength = MENU_MAX_LENGTH,
  disabled = false,
}) {
  const boxRef = useRef(null);
  const nextSelection = useRef(null);

  // after a toolbar button changed the text, select what it changed
  useLayoutEffect(() => {
    const box = boxRef.current;
    if (nextSelection.current && box) {
      box.focus();
      box.setSelectionRange(nextSelection.current.start, nextSelection.current.end);
      nextSelection.current = null;
    }
  });

  function apply(change) {
    const box = boxRef.current;
    if (!box || disabled) return;
    const result = change(value, box.selectionStart, box.selectionEnd);
    if (result.value.length > maxLength) return;
    nextSelection.current = { start: result.start, end: result.end };
    onChange(result.value);
  }

  const bold = (text, start, end) => toggleWrap(text, start, end, "**");
  const italic = (text, start, end) => toggleWrap(text, start, end, "*");

  function handleKeyDown(event) {
    if (!(event.ctrlKey || event.metaKey)) return;
    const key = event.key.toLowerCase();
    if (key === "b") {
      event.preventDefault();
      apply(bold);
    } else if (key === "i") {
      event.preventDefault();
      apply(italic);
    }
  }

  const left = maxLength - value.length;

  return (
    <div className="me-editor">
      <label className="me-label" htmlFor={id}>
        {label}
      </label>

      <div className="me-toolbar" role="toolbar" aria-label="Formatting" aria-controls={id}>
        <button
          type="button"
          className="me-tool"
          onClick={() => apply(bold)}
          disabled={disabled}
          aria-label="Bold"
          title="Bold (Ctrl+B)"
        >
          <strong>B</strong>
        </button>
        <button
          type="button"
          className="me-tool"
          onClick={() => apply(italic)}
          disabled={disabled}
          aria-label="Italic"
          title="Italic (Ctrl+I)"
        >
          <em>I</em>
        </button>
        <button
          type="button"
          className="me-tool"
          onClick={() => apply(toggleList)}
          disabled={disabled}
          aria-label="List item"
          title="Make a list of the selected lines"
        >
          • List
        </button>
        <button
          type="button"
          className="me-tool"
          onClick={() => apply(indentItem)}
          disabled={disabled}
          aria-label="Sub-item"
          title="Put the selected lines one level deeper"
        >
          ↳ Sub-item
        </button>
      </div>

      <textarea
        id={id}
        ref={boxRef}
        className="me-box"
        rows={7}
        maxLength={maxLength}
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
        aria-describedby={`${id}-help`}
      />

      <p className="me-help" id={`${id}-help`}>
        <span>
          Use **bold**, *italic*, a line starting with “- ” for a list, and two more spaces before
          “- ” for a sub-item.
        </span>
        <span className={left < 100 ? "me-count me-count--low" : "me-count"}>
          {value.length} / {maxLength}
        </span>
      </p>

      <section className="me-preview" aria-labelledby={`${id}-preview`}>
        <h3 id={`${id}-preview`}>Preview</h3>
        {value.trim() ? <MenuText text={value} /> : <p className="me-empty">Nothing to show yet.</p>}
      </section>
    </div>
  );
}
