import React, { useEffect, useId, useRef } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import "./LogoutButton.css";

// The "Log out" button of every page. It never logs out straight away: it opens a
// confirmation dialog first, so a misclick does not end the session. When the user
// confirms, the /logout page ends the session and shows the login page with a message.
// `className` styles the button that opens the dialog (each page has its own look).
export default function LogoutButton({ className, children = "Log out" }) {
  const navigate = useNavigate();
  const dialogRef = useRef(null);
  const titleId = useId();

  // a click outside the box (on the dimmed page) closes the dialog. The click on the dimmed
  // page is reported as a click on the <dialog> itself, so the position tells it apart from
  // a click on the box
  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return undefined;
    function closeOnOutsideClick(event) {
      const box = dialog.getBoundingClientRect();
      const inside =
        event.clientX >= box.left &&
        event.clientX <= box.right &&
        event.clientY >= box.top &&
        event.clientY <= box.bottom;
      if (!inside) dialog.close();
    }
    dialog.addEventListener("click", closeOnOutsideClick);
    return () => dialog.removeEventListener("click", closeOnOutsideClick);
  }, []);

  function openDialog() {
    dialogRef.current?.showModal();
  }

  function closeDialog() {
    dialogRef.current?.close();
  }

  function confirmLogout() {
    closeDialog();
    navigate("/logout");
  }

  return (
    <>
      <button type="button" className={className} onClick={openDialog}>
        {children}
      </button>

      {/* the native <dialog>: Esc closes it and the focus stays inside while it is open.
          It is drawn at the end of <body>, so the styles of the page around the button
          (for example the headings and paragraphs of the home page) do not reach it */}
      {createPortal(
        <dialog ref={dialogRef} className="lo-dialog" aria-labelledby={titleId}>
          <h2 id={titleId} className="lo-title">
            Log out
          </h2>
          <p className="lo-text">Do you really want to log out?</p>
          <div className="lo-actions">
            <button type="button" className="lo-btn lo-btn--ghost" onClick={closeDialog}>
              Cancel
            </button>
            <button type="button" className="lo-btn lo-btn--primary" onClick={confirmLogout}>
              Log out
            </button>
          </div>
        </dialog>,
        document.body
      )}
    </>
  );
}
