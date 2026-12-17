import React from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ROLES, isStaff } from "../auth/roles";
import LogoutButton from "./LogoutButton";
import "../auth/auth.css";

// The one top bar of the whole site: links depend on the role.
export default function NavBar() {
  const { user } = useAuth();
  const { pathname, search } = useLocation();
  // "My bookings" and "My hikes" are views of the same page (/my-bookings): the registered
  // hikes and the travel log are "My hikes", the rest of /my-bookings (also /my-bookings/edit)
  // is "My bookings"
  const view = new URLSearchParams(search).get("view");
  const onMyHikes = pathname === "/my-bookings" && (view === "hikes" || view === "travel-log");
  const onMyBookings = (pathname === "/my-bookings" || pathname.startsWith("/my-bookings/")) && !onMyHikes;

  return (
    <header className="au-nav">
      <Link to="/" className="au-brand" aria-label="Mountain Hut home">
        <span className="au-brand-mark">▲</span>
        <span>
          <strong>Mountain Hut</strong>
          <small>Table reservations</small>
        </span>
      </Link>

      <nav className="au-links" aria-label="Main">
        <NavLink to="/">Home</NavLink>
        {user?.role === ROLES.HIKER && <NavLink to="/booking">Book a table</NavLink>}
        {user?.role === ROLES.HIKER && (
          <Link
            to="/my-bookings"
            className={onMyBookings ? "active" : undefined}
            aria-current={onMyBookings ? "page" : undefined}
          >
            My bookings
          </Link>
        )}
        {user?.role === ROLES.HIKER && (
          <Link
            to="/my-bookings?view=hikes"
            className={onMyHikes ? "active" : undefined}
            aria-current={onMyHikes ? "page" : undefined}
          >
            My hikes
          </Link>
        )}
        {user?.role === ROLES.HIKER && <NavLink to="/register-hike">Register hike</NavLink>}
        {isStaff(user) && <NavLink to="/staff/slots">Slots</NavLink>}
        {isStaff(user) && <NavLink to="/staff/active-hikes">Active hikes</NavLink>}
      </nav>

      <div className="au-nav-actions">
        {user ? (
          <>
            <span className="au-user">
              <span className="au-avatar" aria-hidden="true">
                {user.username.charAt(0).toUpperCase()}
              </span>
              <span>
                <strong>{user.username}</strong>
                <small>{user.role}</small>
              </span>
            </span>
            <LogoutButton className="au-btn au-btn--ghost" />
          </>
        ) : (
          <>
            <Link to="/login" className="au-btn au-btn--ghost">
              Log in
            </Link>
            <Link to="/register" className="au-btn au-btn--primary">
              Register
            </Link>
          </>
        )}
      </div>
    </header>
  );
}
