"""
Unit tests of the overdue-hike emails to the wardens (app/services/notification.py):
send_overdue_alert (the hiker is late) and send_hike_arrived (the overdue hiker arrived safely).
Both send a plain-text body with the HTML design as an alternative.

smtplib.SMTP is replaced by a mock: no email leaves the machine. Run from the backend folder with:

    python -m pytest backend_test/unitTest/test_unit_hike_status_emails.py -v
"""
import smtplib
from dataclasses import replace
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

import pytest

import app.services.notification as notification
from app.services.notification import (
    ArrivalAlert,
    OverdueAlert,
    PartyMemberAlert,
    send_hike_arrived,
    send_overdue_alert,
)

UTC = ZoneInfo("UTC")
WARDENS = ["luca.bonetti@hut.example", "sara.galli@hut.example"]


@pytest.fixture
def overdue():
    return OverdueAlert(
        hike_id=7,
        hike_name="Lago Nero",
        destination_name="Rifugio Lago Nero",
        start=datetime(2030, 7, 1, 7, 0, tzinfo=UTC),
        expected_arrival=datetime(2030, 7, 1, 14, 0, tzinfo=UTC),  # 16:00 at the hut (CEST)
        missing_hours=3,
        points=("Colle Nero", "Lago Nero"),
        hiker_name="Anna Rossi",
        hiker_mobile="+39 333 123 4567",
        emergency_contact="Marco Rossi +39 333 765 4321",
        party_members=(PartyMemberAlert("Sara", "Neri", "+39 333 555 6666"),),
    )


@pytest.fixture
def arrival():
    return ArrivalAlert(
        hike_id=7,
        hike_name="Lago Nero",
        destination_name="Rifugio Lago Nero",
        expected_arrival=datetime(2030, 7, 1, 14, 0, tzinfo=UTC),  # 16:00 at the hut
        arrived_at=datetime(2030, 7, 1, 17, 10, tzinfo=UTC),       # 19:10 at the hut
        hiker_name="Anna Rossi",
        hiker_mobile="+39 333 123 4567",
    )


@pytest.fixture
def smtp(monkeypatch):
    """Replaces smtplib.SMTP: the mock is what `with smtplib.SMTP(...)` yields."""
    server = MagicMock()
    smtp_class = MagicMock()
    smtp_class.return_value.__enter__.return_value = server
    monkeypatch.setattr(notification.smtplib, "SMTP", smtp_class)
    monkeypatch.setattr(notification, "SMTP_HOST", "smtp.test")
    monkeypatch.setattr(notification, "SMTP_USERNAME", "")
    monkeypatch.setattr(notification, "EMAIL_FROM", "hut@test.example")
    return SimpleNamespace(cls=smtp_class, server=server)


def sent_message(smtp):
    [message] = [call.args[0] for call in smtp.server.send_message.call_args_list]
    return message


def parts(message):
    plain = message.get_body(preferencelist=("plain",))
    html = message.get_body(preferencelist=("html",))
    return plain, html


# ---------- send_overdue_alert ----------

def test_overdue_alert_has_plain_text_and_html(smtp, overdue):
    send_overdue_alert(WARDENS, overdue)

    message = sent_message(smtp)
    assert message.get_content_type() == "multipart/alternative"
    plain, html = parts(message)
    assert "the hike is 3 hours late" in plain.get_content()
    body = html.get_content()
    assert "Anna Rossi has not checked in" in body
    assert "Lago Nero" in body
    assert "Rifugio Lago Nero" in body
    assert "3 hours" in body
    assert "+39 333 123 4567" in body
    assert "Marco Rossi +39 333 765 4321" in body
    assert "Sara Neri (+39 333 555 6666)" in body
    assert "Colle Nero<br>Lago Nero" in body
    assert "Party members" in plain.get_content()
    assert "Sara Neri (+39 333 555 6666)" in plain.get_content()


def test_overdue_html_shows_the_hut_time(smtp, overdue):
    send_overdue_alert(WARDENS, overdue)

    _, html = parts(sent_message(smtp))
    assert "at 16:00" in html.get_content()  # 14:00 UTC is 16:00 in Europe/Rome in July


def test_overdue_html_without_hiker_uses_a_placeholder_name(smtp, overdue):
    send_overdue_alert(WARDENS, replace(overdue, hiker_name=None))

    _, html = parts(sent_message(smtp))
    assert "Unknown hiker has not checked in" in html.get_content()


def test_overdue_html_escapes_the_names(smtp, overdue):
    send_overdue_alert(WARDENS, replace(overdue, hike_name="<b>Lago</b>"))

    _, html = parts(sent_message(smtp))
    body = html.get_content()
    assert "&lt;b&gt;Lago&lt;/b&gt;" in body
    assert "<b>Lago</b>" not in body


def test_overdue_alert_falls_back_to_plain_text_when_the_html_fails(smtp, monkeypatch, overdue, caplog):
    monkeypatch.setattr(notification, "render_overdue_hike_html", MagicMock(side_effect=RuntimeError("broken")))

    send_overdue_alert(WARDENS, overdue)

    message = sent_message(smtp)
    assert message.get_content_type() == "text/plain"
    assert "the hike is 3 hours late" in message.get_content()
    assert "HTML version of overdue alert for hike #7 not built" in caplog.text


def test_overdue_alert_without_expected_arrival_is_sent_as_plain_text(smtp, overdue):
    send_overdue_alert(WARDENS, replace(overdue, expected_arrival=None))

    message = sent_message(smtp)
    assert message.get_content_type() == "text/plain"


# ---------- send_hike_arrived ----------

def test_arrival_email_has_plain_text_and_html(smtp, arrival):
    send_hike_arrived(WARDENS, arrival)

    message = sent_message(smtp)
    assert message.get_content_type() == "multipart/alternative"
    plain, html = parts(message)
    assert "the emergency is over" in plain.get_content()
    body = html.get_content()
    assert "Anna Rossi has returned safely" in body
    assert "Situation resolved" in body


def test_arrival_html_shows_the_hut_times(smtp, arrival):
    send_hike_arrived(WARDENS, arrival)

    _, html = parts(sent_message(smtp))
    body = html.get_content()
    assert "at 16:00" in body
    assert "at 19:10" in body


def test_arrival_html_without_hiker_uses_a_placeholder_name(smtp, arrival):
    send_hike_arrived(WARDENS, replace(arrival, hiker_name=None))

    _, html = parts(sent_message(smtp))
    assert "Unknown hiker has returned safely" in html.get_content()


def test_arrival_email_falls_back_to_plain_text_when_the_html_fails(smtp, monkeypatch, arrival, caplog):
    monkeypatch.setattr(notification, "render_hiker_returned_html", MagicMock(side_effect=RuntimeError("broken")))

    send_hike_arrived(WARDENS, arrival)

    message = sent_message(smtp)
    assert message.get_content_type() == "text/plain"
    assert "the emergency is over" in message.get_content()
    assert "HTML version of arrival of hike #7 not built" in caplog.text


@pytest.mark.parametrize("error", [smtplib.SMTPException("refused"), OSError("unreachable")])
def test_overdue_send_failure_is_logged_and_not_raised(smtp, overdue, caplog, error):
    smtp.server.send_message.side_effect = error

    send_overdue_alert(WARDENS, overdue)

    assert "Overdue alert for hike #7 not sent" in caplog.text
