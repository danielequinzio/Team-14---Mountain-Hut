// Calls to the hike endpoints that only the employee and the warden may use.
//
//   GET /hike/active -> [{ id, hiker_id, hiker_name, hiker_surname, hiker_username,
//                          name, destination_name, description,
//                          start_time, expected_arrival,   (UTC, e.g. "2026-12-04T17:47:44Z")
//                          arrived, suggested,
//                          points: [{ id, name, predefined }],
//                          party_size,   (null when the hiker did not declare it)
//                          party_members: [{ id, name, surname, phone_number }] }]
//                      the hikes that have started (or start in the next 5 minutes) and
//                      whose hiker has not confirmed the arrival yet, the earliest
//                      expected return first
//
// The session cookie is sent with every request (credentials: "include").

import { API_BASE_URL, ApiError, describeError } from "../auth/authApi";

async function request(path) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, { credentials: "include" });
  } catch {
    throw new ApiError("Cannot reach the server. Check that the backend is running.", 0);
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

export function listActiveHikes() {
  return request("/hike/active");
}
