"""
Unit tests of the "arrived safely" email to the wardens: compose_arrival_email and send_hike_arrived
(app/services/notification.py). Sent when the hiker of an overdue hike confirms the safe arrival.

smtplib.SMTP is replaced by a mock: no email leaves the machine. Run from the backend folder with:

    python -m pytest backend_test/unitTest/test_unit_arrival_email.py -v
"""
import smtplib
from dataclasses import replace
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

import pytest

import app.services.notification as notification
from app.services.notification import ArrivalAlert, compose_arrival_email, format_delay, send_hike_arrived

HUT_TIMEZONE = ZoneInfo("Europe/Rome")
WARDENS = ["luca.bonetti@hut.example", "sara.galli@hut.example"]


@pytest.fixture
def alert():
    return ArrivalAlert(
        hike_id=12,
        hike_name="Lago Nero",
        destination_name="Rifugio Lago Nero",
        expected_arrival=datetime(2030, 7, 1, 16, 0, tzinfo=HUT_TIMEZONE),
        arrived_at=datetime(2030, 7, 1, 19, 10, tzinfo=HUT_TIMEZONE),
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


# ---------- compose_arrival_email ----------

def test_email_tells_the_wardens_the_emergency_is_over(alert):
    message = compose_arrival_email(WARDENS, alert)

    assert message["Subject"] == "Hike #12 - Anna Rossi - arrived safely"
    assert message["To"] == "luca.bonetti@hut.example, sara.galli@hut.example"
    body = message.get_content()
    assert "confirmed the safe arrival: the emergency is over" in body
    for line in (
        "Hike: Lago Nero",
        "Destination: Rifugio Lago Nero",
        "Expected arrival: 01/07/2030 16:00",
        "Arrival confirmed: 01/07/2030 19:10",
        "Late by: 3h 10m",
        "Hiker: Anna Rossi",
        "Hiker mobile number: +39 333 123 4567",
    ):
        assert line in body


def test_times_are_shown_in_the_hut_timezone(alert):
    utc = ZoneInfo("UTC")
    alert = replace(alert, expected_arrival=datetime(2030, 7, 1, 14, 0, tzinfo=utc),
                    arrived_at=datetime(2030, 7, 1, 17, 10, tzinfo=utc))

    body = compose_arrival_email(WARDENS, alert).get_content()

    assert "Expected arrival: 01/07/2030 16:00" in body  # CEST, UTC+2
    assert "Arrival confirmed: 01/07/2030 19:10" in body


def test_hiker_details_are_left_out_when_unknown(alert):
    message = compose_arrival_email(WARDENS, replace(alert, hiker_name=None, hiker_mobile=None))

    assert message["Subject"] == "Hike #12 - arrived safely"
    body = message.get_content()
    assert "Hiker:" not in body
    assert "Hiker mobile number:" not in body


@pytest.mark.parametrize("arrived_at, expected", [
    (datetime(2030, 7, 1, 18, 5, tzinfo=HUT_TIMEZONE), "2h 05m"),
    (datetime(2030, 7, 1, 22, 0, tzinfo=HUT_TIMEZONE), "6h 00m"),
    (datetime(2030, 7, 1, 15, 0, tzinfo=HUT_TIMEZONE), "0h 00m"),  # never negative
])
def test_format_delay(alert, arrived_at, expected):
    assert format_delay(replace(alert, arrived_at=arrived_at)) == expected


# ---------- send_hike_arrived ----------

def test_send_delivers_one_email_to_every_warden(smtp, alert):
    send_hike_arrived(WARDENS, alert)

    smtp.cls.assert_called_once_with("smtp.test", notification.SMTP_PORT, timeout=notification.SMTP_TIMEOUT_SECONDS)
    [sent] = [call.args[0] for call in smtp.server.send_message.call_args_list]
    assert sent["Subject"] == "Hike #12 - Anna Rossi - arrived safely"
    assert sent["To"] == ", ".join(WARDENS)


def test_send_without_wardens_is_skipped(smtp, alert, caplog):
    send_hike_arrived([], alert)

    smtp.cls.assert_not_called()
    assert "No warden with an email: arrival of hike #12 not sent" in caplog.text


def test_send_is_skipped_without_smtp_host(smtp, monkeypatch, alert, caplog):
    monkeypatch.setattr(notification, "SMTP_HOST", "")

    send_hike_arrived(WARDENS, alert)

    smtp.cls.assert_not_called()
    assert "SMTP_HOST not set: arrival of hike #12 not sent" in caplog.text


@pytest.mark.parametrize("error", [smtplib.SMTPException("refused"), OSError("unreachable"), ValueError("bad")])
def test_send_failure_is_logged_and_not_raised(smtp, alert, caplog, error):
    smtp.server.send_message.side_effect = error

    send_hike_arrived(WARDENS, alert)

    assert "Arrival of hike #12 not sent" in caplog.text
