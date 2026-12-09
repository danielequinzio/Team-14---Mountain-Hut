import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import OverdueToast from "./OverdueToast";
import { useAuth } from "../auth/AuthContext";
import { ROLES } from "../auth/roles";

// TODO: replace with the overdue-notifications endpoint once it exists
function minutesAgo(min) {
  return new Date(Date.now() - min * 60_000).toISOString();
}

const MOCK_ALERTS = [
  { id: 1, hiker_name: "Mario Rossi", hike_name: "Rifugio Quintino Sella", expected_arrival: minutesAgo(135) },
  { id: 2, hiker_name: "Giulia Bianchi", hike_name: "Colle del Gigante", expected_arrival: minutesAgo(40) },
  { id: 3, hiker_name: "Luca Verdi", hike_name: "Lago Nero", expected_arrival: minutesAgo(250) },
];

// Overdue-hike popup, shown on every page but only to the warden; for now it shows fixed sample data.
export default function OverdueAlerts() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [alerts, setAlerts] = useState(MOCK_ALERTS);

  if (user?.role !== ROLES.WARDEN) return null;

  return (
    <OverdueToast
      alerts={alerts}
      onAcknowledge={(id) => setAlerts((list) => list.filter((a) => a.id !== id))}
      onDetails={() => navigate("/staff/active-hikes")}
    />
  );
}
