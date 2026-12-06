// Times of the hikes on the staff "Active hikes" page.
//
// The backend sends the times in UTC. The hut works in Italian time, so what is shown
// is converted to Europe/Rome (see slotUtils.js).

import { HUT_TIME_ZONE, formatTime, hutDay } from "./slotUtils";

const dayAndTimeFormat = new Intl.DateTimeFormat("en-GB", {
  weekday: "short",
  day: "numeric",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
  timeZone: HUT_TIME_ZONE,
});

// A hike is "due soon" when the hiker is expected back in less than this
export const DUE_SOON_MINUTES = 15;

// How long the hike is overdue, in whole minutes: 0 or less means not late yet.
export function minutesLate(expectedIso, nowMs) {
  return Math.floor((nowMs - new Date(expectedIso).getTime()) / 60000);
}

// How long until the hike starts, in whole minutes rounded up: 0 or less means it has
// started. The backend also sends the hikes that start in the next few minutes.
export function minutesToStart(startIso, nowMs) {
  return Math.ceil((new Date(startIso).getTime() - nowMs) / 60000);
}

// 25 -> "25 min", 130 -> "2 h 10 min", 125 -> "2 h 5 min", 1500 -> "1 day 1 h"
export function formatDuration(totalMinutes) {
  const minutes = Math.max(Math.round(totalMinutes), 0);
  if (minutes < 60) return `${minutes} min`;

  const days = Math.floor(minutes / 1440);
  const hours = Math.floor((minutes % 1440) / 60);
  const rest = minutes % 60;

  if (days > 0) return `${days} ${days === 1 ? "day" : "days"}${hours ? ` ${hours} h` : ""}`;
  return rest ? `${hours} h ${rest} min` : `${hours} h`;
}

// "14:30" for a time today, "Sat 5 Dec, 14:30" for another day (hut time).
export function formatMoment(iso, nowMs) {
  if (hutDay(iso) === hutDay(new Date(nowMs).toISOString())) return formatTime(iso);
  return dayAndTimeFormat.format(new Date(iso));
}

// Where a hike stands: { late, minutes } where minutes is how long it is late, or how long
// is left until the expected return.
export function returnStatus(expectedIso, nowMs) {
  const late = minutesLate(expectedIso, nowMs);
  if (late > 0) return { late: true, minutes: late };
  return { late: false, minutes: Math.max(Math.ceil((new Date(expectedIso).getTime() - nowMs) / 60000), 0) };
}

// The late hikes come first, the one waiting longest at the top; then the others, the one
// expected back first at the top. That is the same as sorting by expected return.
export function sortByReturn(hikes) {
  return [...hikes].sort(
    (a, b) => new Date(a.expected_arrival).getTime() - new Date(b.expected_arrival).getTime() || a.id - b.id
  );
}
