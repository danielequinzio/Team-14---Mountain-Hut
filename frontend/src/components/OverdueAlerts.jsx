import React, { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import OverdueToast from "./OverdueToast";
import { useAuth } from "../auth/AuthContext";
import { isStaff } from "../auth/roles";
import { acknowledgeNotification, getNotification } from "../api";

const RELOAD_MS = 15_000; // same pace as the Active hikes page
const DETAILS_PATH = "/staff/active-hikes"; // "Details" opens it; the popup steps aside there
const LEAVE_MS = 220; // length of the exit animation (ot-out in OverdueToast.css)

function prefersReducedMotion() {
  return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
}

// GET /hike/overdue -> the shape OverdueToast expects. Alerts already acknowledged need no popup:
// a newer notification, or the hiker's safe arrival, comes back unacknowledged.
function toAlerts(hikes) {
  return hikes
    .filter((hike) => !hike.notified)
    .map((hike) => ({
      id: hike.id,
      hiker_name: `${hike.hiker_name} ${hike.hiker_surname}`,
      hike_name: hike.name,
      expected_arrival: hike.expected_arrival,
      arrived: hike.arrived,
    }));
}

// Overdue-hike popup, shown on every page to the staff (warden and employees).
export default function OverdueAlerts() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [alerts, setAlerts] = useState([]);
  const staff = isStaff(user);

  useEffect(() => {
    if (!staff) {
      setAlerts([]);
      return undefined;
    }

    let cancelled = false;
    async function load() {
      try {
        const hikes = await getNotification();
        if (!cancelled) setAlerts(toAlerts(hikes));
      } catch {
        // keep the last list: the popup must not get in the way when the server is unreachable
      }
    }

    void load();
    const reload = setInterval(load, RELOAD_MS);
    return () => {
      cancelled = true;
      clearInterval(reload);
    };
  }, [staff]);

  // On the details page, with no alerts left, or after logging out the popup is not wanted:
  // it stays mounted for LEAVE_MS with the last alerts it showed, so it can slide out.
  const wanted = staff && pathname !== DETAILS_PATH && alerts.length > 0;
  const [mounted, setMounted] = useState(wanted);
  const [leaving, setLeaving] = useState(false);
  const lastAlerts = useRef(alerts);
  if (alerts.length > 0) lastAlerts.current = alerts;

  useEffect(() => {
    if (wanted) {
      setMounted(true);
      setLeaving(false);
      return undefined;
    }
    if (!mounted) return undefined;
    if (prefersReducedMotion()) {
      setMounted(false);
      return undefined;
    }
    setLeaving(true);
    const timer = setTimeout(() => {
      setMounted(false);
      setLeaving(false);
    }, LEAVE_MS);
    return () => clearTimeout(timer);
  }, [wanted, mounted]);

  // hidden straight away; if the server doesn't record it, the alert comes back
  async function acknowledge(id) {
    const alert = alerts.find((item) => item.id === id);
    setAlerts((list) => list.filter((item) => item.id !== id));
    try {
      await acknowledgeNotification(id);
    } catch {
      if (alert) setAlerts((list) => (list.some((item) => item.id === id) ? list : [...list, alert]));
    }
  }

  if (!mounted) return null;

  return (
    <OverdueToast
      alerts={wanted ? alerts : lastAlerts.current}
      leaving={leaving}
      onAcknowledge={acknowledge}
      onDetails={() => navigate(DETAILS_PATH)}
    />
  );
}
