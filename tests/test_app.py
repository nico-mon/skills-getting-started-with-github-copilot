from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


ACTIVITY_NAME = "Robotics Club"
SIGNUP_URL = f"/activities/{quote(ACTIVITY_NAME, safe='')}/signup"
EXISTING_EMAIL = "student@example.com"


@pytest.fixture
def client(monkeypatch):
    test_activities = {
        ACTIVITY_NAME: {
            "description": "Build robots",
            "schedule": "Mondays at 3:00 PM",
            "max_participants": 4,
            "participants": [EXISTING_EMAIL],
        }
    }
    monkeypatch.setattr(app_module, "activities", test_activities)

    with TestClient(app_module.app) as test_client:
        yield test_client


def test_get_activities_returns_activity_data(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json()[ACTIVITY_NAME]["participants"] == [EXISTING_EMAIL]


def test_signup_adds_participant(client):
    email = "new-student@example.com"

    response = client.post(SIGNUP_URL, params={"email": email})

    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {ACTIVITY_NAME}"}
    assert client.get("/activities").json()[ACTIVITY_NAME]["participants"] == [
        EXISTING_EMAIL,
        email,
    ]


def test_signup_rejects_duplicate_participant(client):
    response = client.post(SIGNUP_URL, params={"email": EXISTING_EMAIL})

    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up for this activity"
    assert client.get("/activities").json()[ACTIVITY_NAME]["participants"] == [
        EXISTING_EMAIL
    ]


def test_signup_rejects_unknown_activity(client):
    response = client.post(
        "/activities/Unknown%20Club/signup",
        params={"email": EXISTING_EMAIL},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(client):
    response = client.delete(SIGNUP_URL, params={"email": EXISTING_EMAIL})

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {EXISTING_EMAIL} from {ACTIVITY_NAME}"
    }
    assert client.get("/activities").json()[ACTIVITY_NAME]["participants"] == []


def test_unregister_rejects_unregistered_participant(client):
    response = client.delete(SIGNUP_URL, params={"email": "other-student@example.com"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_unregister_rejects_unknown_activity(client):
    response = client.delete(
        "/activities/Unknown%20Club/signup",
        params={"email": EXISTING_EMAIL},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
