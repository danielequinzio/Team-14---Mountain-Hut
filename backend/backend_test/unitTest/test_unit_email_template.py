from datetime import datetime
from html.parser import HTMLParser
from types import SimpleNamespace
from unittest.mock import MagicMock
from zoneinfo import ZoneInfo

import pytest

import app.services.notification as notification
from app.services.email_template import (
    format_long_date,
    render_account_html,
    render_cancellation_html,
    render_change_html,
    render_html,
    render_hiker_returned_html,
    render_overdue_hike_html,
    render_password_reset_html,
)
from app.services.notification import (
    AccountCreated,
    BookingConfirmation,
    PartyMemberAlert,
    compose_email,
    send_booking_confirmation,
)

HUT_TIMEZONE = ZoneInfo("Europe/Rome")


@pytest.fixture
def confirmation():
    return BookingConfirmation(
        recipient="anna.rossi@mail.example",
        hiker_name="Anna Rossi",
        reference="BK-000042",
        start=datetime(2030, 1, 1, 12, 0, tzinfo=HUT_TIMEZONE),
        end=datetime(2030, 1, 1, 13, 30, tzinfo=HUT_TIMEZONE),
        party_size=4,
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


def with_requirements(confirmation, requirements):
    return BookingConfirmation(**{**confirmation.__dict__, "requirements": requirements})


class _Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.urls = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.urls += [value for name, value in attrs if name in ("src", "href") and value]


def test_html_contains_every_detail_required_by_mh03(confirmation):
    html = render_html(confirmation)

    assert "Anna Rossi" in html  # the name of the hiker
    assert "BK-000042" in html  # the booking reference
    assert "Tuesday, 1 January 2030" in html  # the date
    assert "12:00 &ndash; 13:30" in html  # the time slot
    assert "4 guests" in html  # the party size


def test_html_uses_the_hut_time_not_utc(confirmation):
    # 12:00 in Rome is 11:00 UTC in winter: the email must say 12:00
    assert "11:00" not in render_html(confirmation)


def test_html_says_one_guest_in_the_singular(confirmation):
    one = BookingConfirmation(**{**confirmation.__dict__, "party_size": 1})

    assert "1 guest<" in render_html(one)
    assert "1 guests" not in render_html(one)


def test_html_omits_requirements_when_there_are_none(confirmation):
    assert "Party requirements" not in render_html(confirmation)
    assert "Party requirements" not in render_html(with_requirements(confirmation, "   "))


def test_html_shows_requirements_and_keeps_line_breaks(confirmation):
    html = render_html(with_requirements(confirmation, "1 vegan, peanut allergy\n2 vegetarians"))

    assert "Party requirements" in html
    assert "1 vegan, peanut allergy<br>2 vegetarians" in html


def test_html_escapes_user_supplied_text(confirmation):
    evil = BookingConfirmation(
        **{**confirmation.__dict__, "hiker_name": "<script>alert(1)</script> & Co", "requirements": "<img src=x onerror=alert(2)>"}
    )

    html = render_html(evil)

    assert "<script>" not in html
    assert "<img src=x" not in html
    assert "&lt;script&gt;" in html
    assert "&amp; Co" in html
    assert "&lt;img src=x onerror=alert(2)&gt;" in html


def test_html_is_a_well_formed_standalone_page_without_external_resources(confirmation):
    html = render_html(with_requirements(confirmation, "Nut allergy"))
    collector = _Collector()
    collector.feed(html)

    assert html.startswith("<!DOCTYPE html>")
    assert '<html lang="en">' in html
    assert '<meta charset="utf-8">' in html
    assert collector.urls == []  # no images, fonts or links to load from elsewhere
    assert "<style" not in html and "<link" not in html  # inline styles only, for email clients


def test_long_date_does_not_depend_on_the_server_locale():
    assert format_long_date(datetime(2026, 11, 6)) == "Friday, 6 November 2026"
    assert format_long_date(datetime(2027, 3, 1)) == "Monday, 1 March 2027"


def test_sent_message_is_plain_text_plus_html(smtp, confirmation):
    send_booking_confirmation(confirmation)

    sent = smtp.server.send_message.call_args.args[0]
    assert sent.get_content_type() == "multipart/alternative"
    kinds = [part.get_content_type() for part in sent.iter_parts()]
    assert kinds == ["text/plain", "text/html"]  # plain text first: clients show the last part they can
    assert sent["To"] == "anna.rossi@mail.example"
    assert sent["Subject"] == "Booking confirmation BK-000042"


def test_plain_text_part_is_unchanged(smtp, confirmation):
    send_booking_confirmation(confirmation)

    sent = smtp.server.send_message.call_args.args[0]
    plain = sent.get_body(preferencelist=("plain",)).get_content()
    assert plain == compose_email(confirmation).get_content()


def test_plain_text_is_still_sent_when_the_html_cannot_be_built(smtp, confirmation, monkeypatch, caplog):
    def broken(_confirmation):
        raise RuntimeError("template bug")

    monkeypatch.setattr(notification, "render_html", broken)

    send_booking_confirmation(confirmation)

    sent = smtp.server.send_message.call_args.args[0]
    assert sent.get_content_type() == "text/plain"
    assert "BK-000042" in sent.get_content()
    assert "HTML version of BK-000042 not built" in caplog.text


def test_account_html_contains_details_and_is_escaped():
    account = AccountCreated(
        recipient="anna@example.com",
        name="<Anna>",
        surname="Rossi",
        username="anna.rossi",
        mobile_number="+39 333",
        password="<temp-pass>",
    )

    html = render_account_html(account, "https://example.test/login?a=1&b=2")

    assert "Welcome, &lt;Anna&gt; Rossi." in html
    assert "anna@example.com" in html
    assert "&lt;temp-pass&gt;" in html
    assert "https://example.test/login?a=1&amp;b=2" in html
    assert "<script>" not in html


def test_change_html_contains_new_details_and_requirements(confirmation):
    changed = BookingConfirmation(
        **{
            **confirmation.__dict__,
            "start": datetime(2030, 1, 2, 15, 0, tzinfo=HUT_TIMEZONE),
            "end": datetime(2030, 1, 2, 16, 30, tzinfo=HUT_TIMEZONE),
            "requirements": "Vegan meal",
        }
    )

    html = render_change_html(changed)

    assert "Booking changed" in html
    assert "Wednesday, 2 January 2030" in html
    assert "15:00 &ndash; 16:30" in html
    assert "Party requirements" in html
    assert "Vegan meal" in html


def test_password_reset_html_contains_link_and_expiry():
    expiry = datetime(2030, 2, 3, 14, 30)

    html = render_password_reset_html("https://example.test/reset?token=a&b=2", expiry)

    assert "Reset your password" in html
    assert "https://example.test/reset?token=a&amp;b=2" in html
    assert "03/02/2030 14:30 UTC" in html


def test_cancellation_html_contains_reference_and_date(confirmation):
    cancelled = with_requirements(confirmation, "Vegetarian meal")
    html = render_cancellation_html(cancelled)

    assert "Booking cancelled" in html
    assert "BK-000042" in html
    assert "Tuesday, 1 January 2030" in html
    assert "Party requirements" in html
    assert "Vegetarian meal" in html


def test_overdue_hike_html_contains_alert_details_and_escapes_user_text():
    html = render_overdue_hike_html(
        hiker_name="<Anna>",
        hike_name="Ridge <Route>",
        destination_name="Summit & Lake",
        expected_arrival=datetime(2030, 1, 1, 13, 30, tzinfo=HUT_TIMEZONE),
        missing_hours=2,
    )

    assert "Overdue hiker alert" in html
    assert "Tuesday, 1 January 2030 at 13:30" in html
    assert "2 hours" in html
    assert "&lt;Anna&gt;" in html
    assert "Ridge &lt;Route&gt;" in html
    assert "Summit &amp; Lake" in html
    assert "<Anna>" not in html



def test_overdue_hike_html_shows_contacts_and_route_in_order_escaped():
    html = render_overdue_hike_html(
        hiker_name="Anna Rossi",
        hike_name="Lago Nero",
        destination_name="Rifugio Lago Nero",
        expected_arrival=datetime(2030, 1, 1, 13, 30, tzinfo=HUT_TIMEZONE),
        missing_hours=3,
        hiker_mobile="+39 333 123 4567",
        emergency_contact="Marco <brother>",
        points=("Colle Nero", "Lago & Baita"),
        party_members=(
            PartyMemberAlert("<Sara>", "Neri", "+39 333 765 4321"),
            PartyMemberAlert("Luca", "Verdi", None),
        ),
    )

    assert "Hiker mobile" in html
    assert "+39 333 123 4567" in html
    assert "Emergency contact" in html
    assert "Marco &lt;brother&gt;" in html
    assert "Colle Nero<br>Lago &amp; Baita" in html  # one per line, in the hike's order
    assert "Party members" in html
    assert "&lt;Sara&gt; Neri (+39 333 765 4321)<br>Luca Verdi" in html
    assert "<Sara>" not in html


def test_overdue_hike_html_leaves_out_unknown_contacts_and_route():
    html = render_overdue_hike_html(
        hiker_name="Anna Rossi",
        hike_name="Lago Nero",
        destination_name="Rifugio Lago Nero",
        expected_arrival=datetime(2030, 1, 1, 13, 30, tzinfo=HUT_TIMEZONE),
        missing_hours=3,
        hiker_mobile="  ",
        emergency_contact=None,
        points=("", "  "),
    )

    assert "Hiker mobile" not in html
    assert "Emergency contact" not in html
    assert "Route" not in html
    assert "Party members" not in html

def test_hiker_returned_html_contains_safe_arrival_and_resolution():
    html = render_hiker_returned_html(
        hiker_name="Anna Rossi",
        hike_name="Ridge Route",
        destination_name="Summit",
        expected_arrival=datetime(2030, 1, 1, 13, 30, tzinfo=HUT_TIMEZONE),
        arrived_at=datetime(2030, 1, 1, 16, 5, tzinfo=HUT_TIMEZONE),
    )

    assert "Anna Rossi has returned safely" in html
    assert "Expected return" in html
    assert "Tuesday, 1 January 2030 at 13:30" in html
    assert "Tuesday, 1 January 2030 at 16:05" in html
    assert "Situation resolved" in html
    assert "No further overdue notifications" in html
