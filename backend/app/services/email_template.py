"""HTML version of the booking confirmation email (MH-57).

The plain-text message built by `notification.compose_email` stays the fallback:
`send_booking_confirmation` attaches this HTML as an alternative, so mail clients
that can't show HTML (or have it switched off) still get every detail.

Email clients ignore most modern CSS, so the design uses what they all support:
a table layout, inline styles and no images or web fonts. Every value that comes
from a user (name, requirements) is escaped before it is put into the markup.
"""

from __future__ import annotations

from datetime import datetime
from html import escape
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # notification.py imports this module, so a normal import would be circular
    from app.services.notification import AccountCreated, BookingConfirmation, PartyMemberAlert, ReservationUpdate

# fixed English names: strftime("%A") would follow the server's locale
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)

HUT_NAME = "Mountain Hut"

# colours of the website, so the email feels like the same product
INK = "#17130c"
DARK = "#0d1117"
GOLD = "#e7b96a"
PAPER = "#f4f1ea"
CARD = "#ffffff"
TEXT = "#1d2530"
MUTED = "#6b7684"
LINE = "#e6e1d6"
WARN_BG = "#fff6e5"
WARN_LINE = "#e7b96a"

FONT = "-apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"


def format_long_date(moment) -> str:
    return f"{WEEKDAYS[moment.weekday()]}, {moment.day} {MONTHS[moment.month - 1]} {moment.year}"


def _guests(count: int) -> str:
    return f"{count} guest" if count == 1 else f"{count} guests"


def _text(value: str) -> str:
    """Escapes a user value; line breaks stay line breaks."""
    return escape(value.strip(), quote=True).replace("\r\n", "\n").replace("\n", "<br>")


def _row(label: str, value: str, last: bool = False) -> str:
    border = "" if last else f"border-bottom:1px solid {LINE};"
    return (
        "<tr>"
        f'<td style="padding:14px 0;{border}font-size:13px;color:{MUTED};width:42%;'
        f'font-family:{FONT};">{label}</td>'
        f'<td align="right" style="padding:14px 0;{border}font-size:15px;font-weight:600;'
        f'color:{TEXT};font-family:{FONT};">{value}</td>'
        "</tr>"
    )


def render_html(confirmation: BookingConfirmation) -> str:
    name = escape(confirmation.hiker_name.strip(), quote=True)
    reference = escape(confirmation.reference, quote=True)
    date_text = format_long_date(confirmation.start)
    time_text = f"{confirmation.start:%H:%M} &ndash; {confirmation.end:%H:%M}"

    requirements = ""
    if confirmation.requirements and confirmation.requirements.strip():
        requirements = (
            f'<tr><td style="padding:0 32px 8px;">'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            f'style="background:{WARN_BG};border:1px solid {WARN_LINE};border-radius:10px;">'
            f'<tr><td style="padding:14px 16px;font-family:{FONT};">'
            f'<div style="font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;'
            f'color:#8a5a00;">Party requirements</div>'
            f'<div style="margin-top:6px;font-size:14px;line-height:1.6;color:{TEXT};">'
            f"{_text(confirmation.requirements)}</div>"
            f"</td></tr></table></td></tr>"
        )

    rows = "".join(
        [
            _row("Booking reference", f'<span style="font-family:Consolas,Menlo,monospace;'
                 f"letter-spacing:0.04em;background:{PAPER};padding:4px 8px;border-radius:6px;\">{reference}</span>"),
            _row("Date", date_text),
            _row("Time slot", time_text),
            _row("Party size", _guests(confirmation.party_size), last=True),
        ]
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>Booking confirmation {reference}</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">
Your table is booked: {date_text}, {confirmation.start:%H:%M} &ndash; {confirmation.end:%H:%M}. Reference {reference}.
</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};">
<tr><td align="center" style="padding:28px 12px;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
         style="max-width:600px;background:{CARD};border-radius:16px;overflow:hidden;border:1px solid {LINE};">
    <tr><td style="background:{DARK};padding:22px 32px;">
      <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
        <td style="width:34px;height:34px;background:{GOLD};border-radius:9px;text-align:center;
                   color:{INK};font-size:14px;font-family:{FONT};">&#9650;</td>
        <td style="padding-left:12px;font-family:{FONT};">
          <div style="color:#ffffff;font-size:14px;font-weight:700;letter-spacing:0.06em;">{HUT_NAME}</div>
          <div style="color:#8593a3;font-size:10px;letter-spacing:0.1em;text-transform:uppercase;">Table reservations</div>
        </td>
      </tr></table>
    </td></tr>
    <tr><td style="padding:32px 32px 8px;font-family:{FONT};">
      <div style="font-size:11px;font-weight:700;letter-spacing:0.16em;text-transform:uppercase;color:#b47d1c;">
        Booking confirmed</div>
      <h1 style="margin:10px 0 0;font-size:26px;line-height:1.2;color:{TEXT};letter-spacing:-0.02em;">
        You&rsquo;re all set, {name}.</h1>
      <p style="margin:14px 0 0;font-size:15px;line-height:1.7;color:{MUTED};">
        Your table at the mountain hut has been reserved. Here are the details of your booking.</p>
    </td></tr>
    <tr><td style="padding:12px 32px 20px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             style="border-top:1px solid {LINE};">{rows}</table>
    </td></tr>
    {requirements}
    <tr><td style="padding:12px 32px 32px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             style="background:{PAPER};border-radius:10px;">
        <tr><td style="padding:14px 16px;font-family:{FONT};">
          <div style="font-size:14px;font-weight:700;color:{TEXT};">Please arrive 10 minutes early</div>
          <div style="margin-top:4px;font-size:13px;line-height:1.6;color:{MUTED};">
            Arriving before the start of your time slot helps us accommodate you and make the best use of your reservation.</div>
        </td></tr>
      </table>
    </td></tr>
    <tr><td style="padding:18px 32px;border-top:1px solid {LINE};font-family:{FONT};
                   font-size:12px;line-height:1.6;color:{MUTED};">
      This is an automatic confirmation from {HUT_NAME}. Please keep your booking reference
      <strong style="color:{TEXT};white-space:nowrap;">{reference}</strong> with you.
    </td></tr>
  </table>
</td></tr>
</table>
</body>
</html>
"""


def render_account_html(account: AccountCreated, login_url: str) -> str:
    # every value comes from the staff member who created the account: all escaped
    name = escape(f"{account.name} {account.surname}".strip(), quote=True)
    username = escape(account.username, quote=True)
    email = escape(account.recipient, quote=True)
    mobile = escape(account.mobile_number, quote=True)
    password = escape(account.password, quote=True)
    link = escape(login_url, quote=True)

    rows = "".join(
        [
            _row("Name", name),
            _row("Username", username),
            _row("Email", email),
            _row("Mobile number", mobile),
            _row("Password", f'<span style="font-family:Consolas,Menlo,monospace;'
                 f"letter-spacing:0.04em;background:{PAPER};padding:4px 8px;border-radius:6px;\">{password}</span>",
                 last=True),
        ]
    )
    
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>Your {HUT_NAME} account</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">
Your account at {HUT_NAME} is ready. Log in and change your temporary password.
</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};">
<tr><td align="center" style="padding:28px 12px;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
         style="max-width:600px;background:{CARD};border-radius:16px;overflow:hidden;border:1px solid {LINE};">
    <tr><td style="background:{DARK};padding:22px 32px;">
      <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
        <td style="width:34px;height:34px;background:{GOLD};border-radius:9px;text-align:center;
                   color:{INK};font-size:14px;font-family:{FONT};">&#9650;</td>
        <td style="padding-left:12px;font-family:{FONT};">
          <div style="color:#ffffff;font-size:14px;font-weight:700;letter-spacing:0.06em;">{HUT_NAME}</div>
          <div style="color:#8593a3;font-size:10px;letter-spacing:0.1em;text-transform:uppercase;">Your account</div>
        </td>
      </tr></table>
    </td></tr>
    <tr><td style="padding:32px 32px 8px;font-family:{FONT};">
      <div style="font-size:11px;font-weight:700;letter-spacing:0.16em;text-transform:uppercase;color:#b47d1c;">
        Account created</div>
      <h1 style="margin:10px 0 0;font-size:26px;line-height:1.2;color:{TEXT};letter-spacing:-0.02em;">
        Welcome, {name}.</h1>
      <p style="margin:14px 0 0;font-size:15px;line-height:1.7;color:{MUTED};">
        An account at the mountain hut has been created for you. Here are your details.</p>
    </td></tr>
    <tr><td style="padding:12px 32px 20px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             style="border-top:1px solid {LINE};">{rows}</table>
    </td></tr>
    <tr><td style="padding:0 32px 8px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             style="background:{WARN_BG};border:1px solid {WARN_LINE};border-radius:10px;">
        <tr><td style="padding:14px 16px;font-family:{FONT};">
          <div style="font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;
                      color:#8a5a00;">Temporary password</div>
          <div style="margin-top:6px;font-size:14px;line-height:1.6;color:{TEXT};">
            This password was chosen for you: please change it as soon as you log in.</div>
        </td></tr>
      </table>
    </td></tr>
    <tr><td align="center" style="padding:20px 32px 32px;">
      <a href="{link}" style="display:inline-block;background:{GOLD};color:{INK};font-family:{FONT};
         font-size:15px;font-weight:700;text-decoration:none;padding:12px 28px;border-radius:10px;">Log in</a>
    </td></tr>
    <tr><td style="padding:18px 32px;border-top:1px solid {LINE};font-family:{FONT};
                   font-size:12px;line-height:1.6;color:{MUTED};">
      This is an automatic message from {HUT_NAME}. If you didn&rsquo;t expect it, please contact the hut.
    </td></tr>
  </table>
</td></tr>
</table>
</body>
</html>
"""
# ---------- MH-06: HTML of the change email ----------

def render_change_html(change: BookingConfirmation) -> str:
    name = escape(change.hiker_name.strip(), quote=True)
    reference = escape(change.reference, quote=True)
    date_text = format_long_date(change.start)
    time_text = f"{change.start:%H:%M} &ndash; {change.end:%H:%M}"

    requirements = ""
    if change.requirements and change.requirements.strip():
        requirements = (
            f'<tr><td style="padding:0 32px 8px;">'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            f'style="background:{WARN_BG};border:1px solid {WARN_LINE};border-radius:10px;">'
            f'<tr><td style="padding:14px 16px;font-family:{FONT};">'
            f'<div style="font-size:11px;font-weight:700;letter-spacing:0.08em;'
            f'text-transform:uppercase;color:#8a5a00;">Party requirements</div>'
            f'<div style="margin-top:6px;font-size:14px;line-height:1.6;color:{TEXT};">'
            f"{_text(change.requirements)}</div>"
            f"</td></tr></table></td></tr>"
        )

    rows = "".join([
        _row("Booking reference", f'<span style="font-family:Consolas,Menlo,monospace;'
             f'letter-spacing:0.04em;background:{PAPER};padding:4px 8px;border-radius:6px;">'
             f'{reference}</span>'),
        _row("New date", date_text),
        _row("New time slot", time_text),
        _row("Party size", _guests(change.party_size), last=True),
    ])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>Booking changed {reference}</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">
Your booking has been changed: {date_text}, {time_text}. Reference {reference}.
</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};">
<tr><td align="center" style="padding:28px 12px;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
         style="max-width:600px;background:{CARD};border-radius:16px;overflow:hidden;border:1px solid {LINE};">
    <tr><td style="background:{DARK};padding:22px 32px;">
      <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
        <td style="width:34px;height:34px;background:{GOLD};border-radius:9px;text-align:center;
                   color:{INK};font-size:14px;font-family:{FONT};">&#9650;</td>
        <td style="padding-left:12px;font-family:{FONT};">
          <div style="color:#ffffff;font-size:14px;font-weight:700;letter-spacing:0.06em;">{HUT_NAME}</div>
          <div style="color:#8593a3;font-size:10px;letter-spacing:0.1em;text-transform:uppercase;">Table reservations</div>
        </td>
      </tr></table>
    </td></tr>
    <tr><td style="padding:32px 32px 8px;font-family:{FONT};">
      <div style="font-size:11px;font-weight:700;letter-spacing:0.16em;text-transform:uppercase;color:#b47d1c;">
        Booking changed</div>
      <h1 style="margin:10px 0 0;font-size:26px;line-height:1.2;color:{TEXT};letter-spacing:-0.02em;">
        Your booking has been updated, {name}.</h1>
      <p style="margin:14px 0 0;font-size:15px;line-height:1.7;color:{MUTED};">
        We have saved the changes to your reservation. Here are the new details.</p>
    </td></tr>
    <tr><td style="padding:12px 32px 20px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             style="border-top:1px solid {LINE};">{rows}</table>
    </td></tr>
    {requirements}
    <tr><td style="padding:18px 32px;border-top:1px solid {LINE};font-family:{FONT};
                   font-size:12px;line-height:1.6;color:{MUTED};">
      This is an automatic notification from {HUT_NAME}. Please keep your booking reference
      <strong style="color:{TEXT};white-space:nowrap;">{reference}</strong> with you.
    </td></tr>
  </table>
</td></tr>
</table>
</body>
</html>
"""


def render_password_reset_html(reset_link: str, expire_at) -> str:
    """Branded HTML password-reset email, matching the booking/account emails."""
    safe_link = escape(reset_link, quote=True)
    expiry = escape(expire_at.strftime("%d/%m/%Y %H:%M UTC"), quote=True)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>Reset your {HUT_NAME} password</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};">
<tr><td align="center" style="padding:28px 12px;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
         style="max-width:600px;background:{CARD};border-radius:16px;overflow:hidden;border:1px solid {LINE};">
    <tr><td style="background:{DARK};padding:22px 32px;">
      <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
        <td style="width:34px;height:34px;background:{GOLD};border-radius:9px;text-align:center;
                   color:{INK};font-size:14px;font-family:{FONT};">&#9650;</td>
        <td style="padding-left:12px;font-family:{FONT};">
          <div style="color:#ffffff;font-size:14px;font-weight:700;letter-spacing:0.06em;">{HUT_NAME}</div>
          <div style="color:#8593a3;font-size:10px;letter-spacing:0.1em;text-transform:uppercase;">Account security</div>
        </td>
      </tr></table>
    </td></tr>
    <tr><td style="padding:32px 32px 8px;font-family:{FONT};">
      <div style="font-size:11px;font-weight:700;letter-spacing:0.16em;text-transform:uppercase;color:#b47d1c;">
        Password assistance</div>
      <h1 style="margin:10px 0 0;font-size:26px;line-height:1.2;color:{TEXT};">Reset your password</h1>
      <p style="margin:14px 0 0;font-size:15px;line-height:1.7;color:{MUTED};">
        We received a request to reset the password for your Mountain Hut account.
        Use the button below to choose a new password.</p>
    </td></tr>
    <tr><td align="center" style="padding:22px 32px;">
      <a href="{safe_link}" target="_blank"
         style="display:inline-block;background:{GOLD};color:{INK};font-family:{FONT};
                font-size:15px;font-weight:700;text-decoration:none;padding:13px 28px;border-radius:10px;">
        Reset password
      </a>
    </td></tr>
    <tr><td style="padding:0 32px 28px;font-family:{FONT};">
      <p style="margin:0;font-size:13px;line-height:1.7;color:{MUTED};">
        This link expires on <strong style="color:{TEXT};">{expiry}</strong>.
        For your security, do not share it with anyone.</p>
      <p style="margin:16px 0 0;font-size:13px;line-height:1.7;color:{MUTED};">
        If the button does not work, copy this address into your browser:</p>
      <p style="margin:8px 0 0;font-size:12px;line-height:1.6;word-break:break-all;">
        <a href="{safe_link}" style="color:{TEXT};">{safe_link}</a></p>
    </td></tr>
    <tr><td style="padding:18px 32px;border-top:1px solid {LINE};font-family:{FONT};
                   font-size:12px;line-height:1.6;color:{MUTED};">
      If you did not request a password reset, ignore this email. Your password will remain unchanged.
    </td></tr>
  </table>
</td></tr>
</table>
</body>
</html>
"""


# ---------- MH-08: HTML of the cancellation email ----------

def render_cancellation_html(cancellation: BookingConfirmation) -> str:
    name = escape(cancellation.hiker_name.strip(), quote=True)
    reference = escape(cancellation.reference, quote=True)
    date_text = format_long_date(cancellation.start)
    time_text = f"{cancellation.start:%H:%M} &ndash; {cancellation.end:%H:%M}"

    requirements = ""
    if cancellation.requirements and cancellation.requirements.strip():
        requirements = (
            f'<tr><td style="padding:0 32px 8px;">'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
            f'style="background:{WARN_BG};border:1px solid {WARN_LINE};border-radius:10px;">'
            f'<tr><td style="padding:14px 16px;font-family:{FONT};">'
            f'<div style="font-size:11px;font-weight:700;letter-spacing:0.08em;'
            f'text-transform:uppercase;color:#8a5a00;">Party requirements</div>'
            f'<div style="margin-top:6px;font-size:14px;line-height:1.6;color:{TEXT};">'
            f"{_text(cancellation.requirements)}</div>"
            f"</td></tr></table></td></tr>"
        )

    rows = "".join([
        _row("Booking reference", f'<span style="font-family:Consolas,Menlo,monospace;'
             f'letter-spacing:0.04em;background:{PAPER};padding:4px 8px;border-radius:6px;">'
             f'{reference}</span>'),
        _row("Date", date_text),
        _row("Time slot", time_text),
        _row("Party size", _guests(cancellation.party_size), last=True),
    ])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>Booking cancelled {reference}</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">
Your booking has been cancelled: {date_text}, {time_text}. Reference {reference}.
</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};">
<tr><td align="center" style="padding:28px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
  style="max-width:600px;background:{CARD};border-radius:16px;overflow:hidden;border:1px solid {LINE};">
<tr><td style="background:{DARK};padding:22px 32px;">
  <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
    <td style="width:34px;height:34px;background:{GOLD};border-radius:9px;text-align:center;
      color:{INK};font-size:14px;font-family:{FONT};">&#9650;</td>
    <td style="padding-left:12px;font-family:{FONT};">
      <div style="color:#ffffff;font-size:14px;font-weight:700;letter-spacing:0.06em;">{HUT_NAME}</div>
      <div style="color:#8593a3;font-size:10px;letter-spacing:0.1em;text-transform:uppercase;">Table reservations</div>
    </td>
  </tr></table>
</td></tr>
<tr><td style="padding:32px 32px 8px;font-family:{FONT};">
  <div style="font-size:11px;font-weight:700;letter-spacing:0.16em;text-transform:uppercase;color:#b47d1c;">
  Booking cancelled</div>
  <h1 style="margin:10px 0 0;font-size:26px;line-height:1.2;color:{TEXT};letter-spacing:-0.02em;">
  Your booking has been cancelled, {name}.</h1>
  <p style="margin:14px 0 0;font-size:15px;line-height:1.7;color:{MUTED};">
  We have cancelled your reservation. Here are the details of the cancelled booking.</p>
</td></tr>
<tr><td style="padding:12px 32px 20px;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
    style="border-top:1px solid {LINE};">{rows}</table>
</td></tr>
{requirements}
<tr><td style="padding:18px 32px;border-top:1px solid {LINE};font-family:{FONT};
  font-size:12px;line-height:1.6;color:{MUTED};">
  This is an automatic notification from {HUT_NAME}. If you didn&rsquo;t cancel this booking, please contact the hut.
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""


def _render_hike_status_html(
    *,
    title: str,
    preheader: str,
    eyebrow: str,
    heading: str,
    intro: str,
    rows: str,
    status_label: str,
    status_text: str,
    status_background: str,
    status_border: str,
) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{title}</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">{preheader}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};">
<tr><td align="center" style="padding:28px 12px;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
         style="max-width:600px;background:{CARD};border-radius:16px;overflow:hidden;border:1px solid {LINE};">
    <tr><td style="background:{DARK};padding:22px 32px;">
      <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
        <td style="width:34px;height:34px;background:{GOLD};border-radius:9px;text-align:center;
                   color:{INK};font-size:14px;font-family:{FONT};">&#9650;</td>
        <td style="padding-left:12px;font-family:{FONT};">
          <div style="color:#ffffff;font-size:14px;font-weight:700;letter-spacing:0.06em;">{HUT_NAME}</div>
          <div style="color:#8593a3;font-size:10px;letter-spacing:0.1em;text-transform:uppercase;">Hiker safety</div>
        </td>
      </tr></table>
    </td></tr>
    <tr><td style="padding:32px 32px 8px;font-family:{FONT};">
      <div style="font-size:11px;font-weight:700;letter-spacing:0.16em;text-transform:uppercase;color:#b47d1c;">
        {eyebrow}</div>
      <h1 style="margin:10px 0 0;font-size:26px;line-height:1.2;color:{TEXT};letter-spacing:-0.02em;">
        {heading}</h1>
      <p style="margin:14px 0 0;font-size:15px;line-height:1.7;color:{MUTED};">{intro}</p>
    </td></tr>
    <tr><td style="padding:12px 32px 20px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             style="border-top:1px solid {LINE};">{rows}</table>
    </td></tr>
    <tr><td style="padding:0 32px 24px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
             style="background:{status_background};border:1px solid {status_border};border-radius:10px;">
        <tr><td style="padding:14px 16px;font-family:{FONT};">
          <div style="font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:{TEXT};">
            {status_label}</div>
          <div style="margin-top:6px;font-size:14px;line-height:1.6;color:{TEXT};">{status_text}</div>
        </td></tr>
      </table>
    </td></tr>
    <tr><td style="padding:18px 32px;border-top:1px solid {LINE};font-family:{FONT};
                   font-size:12px;line-height:1.6;color:{MUTED};">
      This is an automatic safety notification from {HUT_NAME}.
    </td></tr>
  </table>
</td></tr>
</table>
</body>
</html>
"""


def render_overdue_hike_html(
    hiker_name: str,
    hike_name: str,
    destination_name: str,
    expected_arrival: datetime,
    missing_hours: int,
    hiker_mobile: str | None = None,
    emergency_contact: str | None = None,
    points: tuple[str, ...] = (),
    party_members: tuple[PartyMemberAlert, ...] = (),
) -> str:
    """Render the overdue-hiker alert email for the warden.

    The contacts and the route are what the wardens need to act: each row is left out when unknown.
    """
    safe_hiker = escape(hiker_name.strip(), quote=True)
    safe_hike = escape(hike_name.strip(), quote=True)
    safe_destination = escape(destination_name.strip(), quote=True)
    expected = f"{format_long_date(expected_arrival)} at {expected_arrival:%H:%M}"
    rows = [_row("Hiker", safe_hiker)]
    if hiker_mobile and hiker_mobile.strip():
        rows.append(_row("Hiker mobile", _text(hiker_mobile)))
    if emergency_contact and emergency_contact.strip():
        rows.append(_row("Emergency contact", _text(emergency_contact)))
    members = []
    for member in party_members:
        name = f"{escape(member.name.strip(), quote=True)} {escape(member.surname.strip(), quote=True)}"
        phone = f" ({_text(member.phone_number)})" if member.phone_number and member.phone_number.strip() else ""
        members.append(f"{name}{phone}")
    if members:
        rows.append(_row("Party members", "<br>".join(members)))
    rows += [
        _row("Hike", safe_hike),
        _row("Destination", safe_destination),
    ]
    route = [_text(point) for point in points if point and point.strip()]
    if route:
        rows.append(_row("Route", "<br>".join(route)))  # one point per line, in the hike's order
    rows += [
        _row("Expected return", expected),
        _row("Time overdue", f"{missing_hours} hours", last=True),
    ]
    rows = "".join(rows)
    return _render_hike_status_html(
        title=f"Overdue hiker alert - {safe_hiker}",
        preheader=f"{safe_hiker} has not checked in after the expected return time.",
        eyebrow="Overdue hiker alert",
        heading=f"{safe_hiker} has not checked in",
        intro="The hiker has not recorded a safe arrival by the expected return time.",
        rows=rows,
        status_label="Action required",
        status_text="Please assess the situation and initiate the appropriate safety procedure.",
        status_background=WARN_BG,
        status_border=WARN_LINE,
    )


def render_hiker_returned_html(
    hiker_name: str,
    hike_name: str,
    destination_name: str,
    expected_arrival: datetime,
    arrived_at: datetime,
) -> str:
    """Render the safe-return email for a hiker who was previously overdue."""
    safe_hiker = escape(hiker_name.strip(), quote=True)
    safe_hike = escape(hike_name.strip(), quote=True)
    safe_destination = escape(destination_name.strip(), quote=True)
    expected = f"{format_long_date(expected_arrival)} at {expected_arrival:%H:%M}"
    arrival = f"{format_long_date(arrived_at)} at {arrived_at:%H:%M}"
    rows = "".join([
        _row("Hiker", safe_hiker),
        _row("Hike", safe_hike),
        _row("Destination", safe_destination),
        _row("Expected return", expected),
        _row("Safe arrival", arrival, last=True),
    ])
    return _render_hike_status_html(
        title=f"Hiker returned safely - {safe_hiker}",
        preheader=f"{safe_hiker} has reported a safe arrival.",
        eyebrow="Overdue hike resolved",
        heading=f"{safe_hiker} has returned safely",
        intro="The hiker has checked in safely. The overdue hike alert is resolved.",
        rows=rows,
        status_label="Situation resolved",
        status_text="No further overdue notifications will be sent for this hike.",
        status_background="#edf8ef",
        status_border="#8ac69a",
    )


# ---------- MH-14: HTML of the email sent when the staff changes a booking ----------

def render_update_html(update: ReservationUpdate) -> str:
    # local import: notification.py imports this module at load time
    from app.services.notification import format_tables

    current = update.current
    name = escape(update.hiker_name.strip(), quote=True)
    reference = escape(update.reference, quote=True)
    date_text = format_long_date(current.start)
    time_text = f"{current.start:%H:%M} &ndash; {current.end:%H:%M}"

    changes = "".join(
        f'<li style="margin:4px 0;">{escape(change, quote=True)}</li>' for change in update.changes
    )
    changes_box = (
        f'<tr><td style="padding:0 32px 8px;">'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="background:{WARN_BG};border:1px solid {WARN_LINE};border-radius:10px;">'
        f'<tr><td style="padding:14px 16px;font-family:{FONT};">'
        f'<div style="font-size:11px;font-weight:700;letter-spacing:0.08em;'
        f'text-transform:uppercase;color:#8a5a00;">What changed</div>'
        f'<ul style="margin:6px 0 0;padding-left:18px;font-size:14px;line-height:1.6;'
        f'color:{TEXT};">{changes}</ul>'
        f"</td></tr></table></td></tr>"
    )

    requirements = ""
    if current.requirements and current.requirements.strip():
        requirements = (
            f'<tr><td style="padding:0 32px 8px;font-family:{FONT};">'
            f'<div style="font-size:11px;font-weight:700;letter-spacing:0.08em;'
            f'text-transform:uppercase;color:{MUTED};">Party requirements</div>'
            f'<div style="margin-top:6px;font-size:14px;line-height:1.6;color:{TEXT};">'
            f"{_text(current.requirements)}</div></td></tr>"
        )

    rows = "".join([
        _row("Booking reference", f'<span style="font-family:Consolas,Menlo,monospace;'
             f'letter-spacing:0.04em;background:{PAPER};padding:4px 8px;border-radius:6px;">'
             f'{reference}</span>'),
        _row("Date", date_text),
        _row("Time slot", time_text),
        _row("Party size", _guests(current.party_size)),
        _row("Tables", escape(format_tables(current.tables), quote=True), last=True),
    ])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>Booking updated {reference}</title>
</head>
<body style="margin:0;padding:0;background:{PAPER};">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">
The hut has changed your booking {reference}: please check the new details.
</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:{PAPER};">
<tr><td align="center" style="padding:28px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
style="max-width:600px;background:{CARD};border-radius:16px;overflow:hidden;border:1px solid {LINE};">
<tr><td style="background:{DARK};padding:22px 32px;">
<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
<td style="width:34px;height:34px;background:{GOLD};border-radius:9px;text-align:center;
color:{INK};font-size:14px;font-family:{FONT};">&#9650;</td>
<td style="padding-left:12px;font-family:{FONT};">
<div style="color:#ffffff;font-size:14px;font-weight:700;letter-spacing:0.06em;">{HUT_NAME}</div>
<div style="color:#8593a3;font-size:10px;letter-spacing:0.1em;text-transform:uppercase;">Table reservations</div>
</td>
</tr></table>
</td></tr>
<tr><td style="padding:32px 32px 8px;font-family:{FONT};">
<div style="font-size:11px;font-weight:700;letter-spacing:0.16em;text-transform:uppercase;color:#b47d1c;">
Booking updated</div>
<h1 style="margin:10px 0 0;font-size:26px;line-height:1.2;color:{TEXT};letter-spacing:-0.02em;">
Your booking has changed, {name}.</h1>
<p style="margin:14px 0 0;font-size:15px;line-height:1.7;color:{MUTED};">
The hut staff has changed your reservation. Please check the new details and re-plan your trip if needed.</p>
</td></tr>
<tr><td style="padding:20px 0 0;"></td></tr>
{changes_box}
<tr><td style="padding:12px 32px 20px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
style="border-top:1px solid {LINE};">{rows}</table>
</td></tr>
{requirements}
<tr><td style="padding:18px 32px;border-top:1px solid {LINE};font-family:{FONT};
font-size:12px;line-height:1.6;color:{MUTED};">
This is an automatic notification from {HUT_NAME}. If the new details don&rsquo;t work for you, please contact the hut.
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>
"""
