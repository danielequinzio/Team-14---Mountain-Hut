import React, { useEffect, useRef, useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import "../auth/auth.css";

export const LOGGED_OUT_NOTICE = "You have been logged out.";

// Where the "Log out" button leads after the user confirms. It ends the session and sends
// the user to the login page with a short message. It is a route of its own so that no
// protected page is on screen while the session ends: a protected page would redirect to
// /login by itself and the message would get lost.
export default function Logout() {
  const { logout } = useAuth();
  const started = useRef(false);
  const [done, setDone] = useState(false);

  useEffect(() => {
    document.title = "Logging out · Mountain Hut";
    if (started.current) return;
    started.current = true;
    // if the server cannot be reached the session is cleared in the browser anyway
    logout()
      .catch(() => {})
      .finally(() => setDone(true));
  }, [logout]);

  if (done) {
    return <Navigate to="/login" replace state={{ notice: LOGGED_OUT_NOTICE }} />;
  }

  return (
    <div className="au-status" role="status">
      Logging out…
    </div>
  );
}
