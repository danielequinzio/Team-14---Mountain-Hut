// Calls to the slot endpoints that only the employee and the warden may use.
//
//   GET /slots?date=YYYY-MM-DD   -> [{ id, start_time, end_time, created_by }]
//   GET /slots/{id}              -> { id, start_time, end_time, created_by,
//                                     tables: [{ id, table_id, seats_booked, seats_free }] }
//   GET /tables                  -> [{ id, number, capacity, location }]
//   GET /slots/week?date=YYYY-MM-DD
//                                -> [{ id, start_time, end_time, created_by }]
//                                   the slots of the Monday-Sunday week of that date
//   POST /slots/week/copy        -> [{ id, start_time, end_time, created_by }]
//                                   body: { source_week, target_week, number_of_weeks }
//                                   the new slots; the slots of the target weeks are replaced
//
// The session cookie is sent with every request (credentials: "include").

import { API_BASE_URL, ApiError, describeError } from "../auth/authApi";

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { credentials: "include", ...options });
  } catch {
    throw new ApiError(
      "Cannot reach the server. Check that the backend is running.",
      0
    );
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    // an empty or non-JSON body: handled below
  }

  if (!response.ok) {
    const { message } = describeError(data, response.status);
    throw new ApiError(message, response.status);
  }

  return data;
}

function get(path) {
  return request(path);
}

// date and fromDate are "YYYY-MM-DD" strings in the hut's time zone.
export function listSlots({ date, fromDate } = {}) {
  const params = new URLSearchParams();
  if (date) params.set("date", date);
  if (fromDate) params.set("from_date", fromDate);
  const query = params.toString();
  return get(`/slots${query ? `?${query}` : ""}`);
}

export function getSlot(id) {
  return get(`/slots/${id}`);
}

export function listTables() {
  return get("/tables");
}

// day is any "YYYY-MM-DD" inside the week.
export function listWeekSlots(day) {
  return get(`/slots/week?date=${encodeURIComponent(day)}`);
}

// sourceWeek and targetWeek are any "YYYY-MM-DD" inside the week.
export function copyWeekSchedule({ sourceWeek, targetWeek, numberOfWeeks }) {
  return request("/slots/week/copy", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      source_week: sourceWeek,
      target_week: targetWeek,
      number_of_weeks: numberOfWeeks,
    }),
  });
}
