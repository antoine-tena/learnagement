"""L'agenda personnel est lu par l'API : hôtes permis, séances rendues, lien jamais divulgué."""

from collections.abc import Callable, Iterator
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from api.dependencies import get_current_active_user
from app import app
from core import calendar_feed
from core.logging import uvicorn_log_config
from core.monitoring import scrub_event
from domains import lnm_calendar
from models.user import User

ADE_LINK = "https://ade-usmb-ro.grenet.fr/jsp/custom/modules/plannings/direct_cal.jsp?data=SECRET"
CALENDAR = (
    "BEGIN:VCALENDAR\r\n"
    "BEGIN:VEVENT\r\nDTSTART:20261221T080000Z\r\nDTEND:20261221T093000Z\r\n"
    "SUMMARY:INFO731 TD\r\nLOCATION:A-101\\, Annecy\r\n"
    "DESCRIPTION:Groupe 1\\nB\r\n ob\r\nEND:VEVENT\r\n"
    "BEGIN:VEVENT\r\nDTSTART;TZID=Europe/Paris:20260701T080000\r\n"
    "DTEND;TZID=Europe/Paris:20260701T100000\r\nSUMMARY:Été\r\nEND:VEVENT\r\n"
    "BEGIN:VEVENT\r\nDTSTART:illisible\r\nDTEND:20261221T093000Z\r\nEND:VEVENT\r\n"
    "END:VCALENDAR\r\n"
)

type FakeAde = Callable[[httpx.Response], list[str]]


@pytest.fixture
def fake_ade(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeAde]:
    """ADE simulé : rend la réponse donnée et la liste des adresses appelées."""
    calendar_feed._events_by_url.clear()

    def install(answer: httpx.Response) -> list[str]:
        called_urls: list[str] = []

        def handle(request: httpx.Request) -> httpx.Response:
            called_urls.append(str(request.url))
            return httpx.Response(
                answer.status_code, content=answer.content, headers=answer.headers
            )

        client = httpx.Client(transport=httpx.MockTransport(handle))
        monkeypatch.setattr(httpx, "stream", client.stream)
        return called_urls

    yield install
    calendar_feed._events_by_url.clear()


@pytest.fixture
def open_calendar(monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[[str], Any]]:
    """Ouvre l'agenda d'un étudiant dont le lien enregistré est donné."""
    user = User(
        id=101,
        prenom="Alice",
        nom="Etudiant",
        main_role="etudiant",
        roles=["connected_user"],
        ExplicitSecondaryK="A",
    )
    app.dependency_overrides[get_current_active_user] = lambda: user

    def call(url: str) -> Any:  # noqa: ANN401
        monkeypatch.setattr(lnm_calendar, "db_request", lambda _user, _request: [{"url": url}])
        return TestClient(app).get("/user/101/calendars/events")

    yield call
    app.dependency_overrides.clear()


def test_events_are_parsed_with_utc_times(
    fake_ade: FakeAde, open_calendar: Callable[[str], Any]
) -> None:
    fake_ade(httpx.Response(200, text=CALENDAR))
    summer, winter = open_calendar(ADE_LINK).json()
    assert (summer["start"], summer["end"]) == ("2026-07-01T06:00:00Z", "2026-07-01T08:00:00Z")
    assert winter == {
        "title": "INFO731 TD",
        "start": "2026-12-21T08:00:00Z",
        "end": "2026-12-21T09:30:00Z",
        "location": "A-101, Annecy",
        "description": "Groupe 1\nBob",
    }


def test_second_reading_does_not_call_ade_again(
    fake_ade: FakeAde, open_calendar: Callable[[str], Any]
) -> None:
    called_urls = fake_ade(httpx.Response(200, text=CALENDAR))
    assert open_calendar(ADE_LINK).json() == open_calendar(ADE_LINK).json()
    assert called_urls == [ADE_LINK]


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://learnagement_mysql:3306/",
        "https://ade-usmb-ro.grenet.fr@evil.example/a.ics",
        "https://ade-usmb-ro.grenet.fr.evil.example/a.ics",
        "https://ade-usmb-ro.grenet.fr:8443/a.ics",
        "file:///etc/passwd",
        "https://[",
    ],
)
def test_unknown_host_is_never_called(
    fake_ade: FakeAde, open_calendar: Callable[[str], Any], url: str
) -> None:
    called_urls = fake_ade(httpx.Response(200, text=CALENDAR))
    assert open_calendar(url).status_code == 422
    assert TestClient(app).post("/user/101/calendars", json={"url": url}).status_code == 422
    assert called_urls == []


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(302, headers={"location": "http://127.0.0.1/"}),
        httpx.Response(500),
        httpx.Response(200, text="<html>Connexion</html>"),
        httpx.Response(200, content=b"BEGIN:VCALENDAR" + b"x" * calendar_feed.CALENDAR_MAX_BYTES),
    ],
    ids=["redirection", "panne", "page de connexion", "trop gros"],
)
def test_unreadable_calendar_is_a_502_without_the_link(
    fake_ade: FakeAde,
    open_calendar: Callable[[str], Any],
    answer: httpx.Response,
    capsys: pytest.CaptureFixture[str],
) -> None:
    called_urls = fake_ade(answer)
    response = open_calendar(ADE_LINK)
    assert response.status_code == 502
    assert called_urls == [ADE_LINK]
    printed = capsys.readouterr()
    assert "calendar.unavailable" in printed.out + printed.err
    assert "SECRET" not in response.text + printed.out + printed.err


def test_allowed_hosts_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(calendar_feed.ALLOWED_HOSTS_ENV, "ade.example.org, Agenda.example.org")
    secured = calendar_feed.secure_calendar_url("webcal://agenda.example.org/a.ics?k=1")
    assert secured == "https://agenda.example.org/a.ics?k=1"
    with pytest.raises(calendar_feed.CalendarLinkRefusedError):
        calendar_feed.secure_calendar_url(ADE_LINK)


def test_called_urls_stay_out_of_the_server_log() -> None:
    assert uvicorn_log_config()["loggers"]["httpx"] == {"level": "WARNING"}


def test_monitoring_drops_the_query_of_every_url() -> None:
    cleaned = scrub_event(
        {
            "exception": {
                "values": [{"stacktrace": {"frames": [{"vars": {"url": repr(ADE_LINK)}}]}}]
            },
            "breadcrumbs": {"values": [{"data": {"http.query": "data=SECRET"}}]},
            "spans": [{"description": f"GET {ADE_LINK}"}],
        }
    )
    assert "SECRET" not in str(cleaned)
    assert "direct_cal.jsp" in str(cleaned)
