from copy import deepcopy

import pytest


def test_root_redirects_to_static_index(client):
    # Arrange
    expected_location = "/static/index.html"

    # Act
    response = client.get("/", follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == expected_location


def test_get_activities_returns_activity_data(client, activity_data):
    # Arrange
    expected_activities = deepcopy(activity_data)

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == expected_activities


def test_signup_adds_participant(client, activity_data):
    # Arrange
    name = "Chess Club"
    email = "new.student@mergington.edu"
    original_participants = list(activity_data[name]["participants"])

    # Act
    response = client.post(f"/activities/{name}/signup", params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {name}"}
    assert activity_data[name]["participants"] == original_participants + [email]


def test_signup_rejects_duplicate_participant(client, activity_data):
    # Arrange
    name = "Chess Club"
    email = activity_data[name]["participants"][0]
    original_activities = deepcopy(activity_data)

    # Act
    response = client.post(f"/activities/{name}/signup", params={"email": email})

    # Assert
    assert response.status_code == 400
    assert response.json() == {"detail": "Student already signed up for this activity"}
    assert activity_data == original_activities


def test_signup_rejects_full_activity(client, activity_data):
    # Arrange
    name = "Chess Club"
    activity = activity_data[name]
    activity["participants"] = [
        f"student{i}@mergington.edu" for i in range(activity["max_participants"])
    ]
    original_activities = deepcopy(activity_data)

    # Act
    response = client.post(
        f"/activities/{name}/signup", params={"email": "new.student@mergington.edu"}
    )

    # Assert
    assert response.status_code == 400
    assert response.json() == {"detail": "Activity is full"}
    assert activity_data == original_activities


def test_unregister_removes_participant(client, activity_data):
    # Arrange
    name = "Chess Club"
    email = activity_data[name]["participants"][0]
    remaining_participants = activity_data[name]["participants"][1:]

    # Act
    response = client.delete(f"/activities/{name}/signup", params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from {name}"}
    assert activity_data[name]["participants"] == remaining_participants


def test_unregister_rejects_nonparticipant(client, activity_data):
    # Arrange
    name = "Chess Club"
    original_activities = deepcopy(activity_data)

    # Act
    response = client.delete(
        f"/activities/{name}/signup", params={"email": "absent@mergington.edu"}
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Student is not signed up for this activity"}
    assert activity_data == original_activities


@pytest.mark.parametrize("method", ["post", "delete"])
def test_signup_routes_reject_unknown_activity(client, activity_data, method):
    # Arrange
    original_activities = deepcopy(activity_data)

    # Act
    response = client.request(
        method, "/activities/Unknown Club/signup", params={"email": "student@mergington.edu"}
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}
    assert activity_data == original_activities


@pytest.mark.parametrize("method", ["post", "delete"])
def test_signup_routes_require_email(client, activity_data, method):
    # Arrange
    original_activities = deepcopy(activity_data)

    # Act
    response = client.request(method, "/activities/Chess Club/signup")

    # Assert
    assert response.status_code == 422
    assert any(
        error["loc"] == ["query", "email"]
        for error in response.json()["detail"]
    )
    assert activity_data == original_activities
