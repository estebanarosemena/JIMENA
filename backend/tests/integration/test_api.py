"""End-to-end tests through the HTTP API against a real PostgreSQL database."""

import pytest

pytestmark = pytest.mark.integration

START = "2030-01-07T09:00:00+00:00"


def make_user(db_session, username, role):
    from app.repositories import UserRepository
    from app.schemas.user import UserCreate
    from app.services.auth_service import AuthService

    AuthService(UserRepository(db_session)).create_user(
        UserCreate(username=username, email=f"{username}@example.com", password="s3cret-pass", role=role)
    )


def login(client, username):
    response = client.post("/auth/login", json={"username": username, "password": "s3cret-pass"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin(client, db_session):
    make_user(db_session, "admin", "admin")
    return login(client, "admin")


@pytest.fixture
def staff(client, db_session, admin):
    make_user(db_session, "staff", "staff")
    return login(client, "staff")


@pytest.fixture
def catalogue(client, admin):
    customer = client.post("/customers", json={"name": "Ana Ruiz", "email": "ana@example.com"}, headers=admin)
    service = client.post("/services", json={"name": "Haircut", "duration_minutes": 30}, headers=admin)
    resource = client.post("/resources", json={"name": "Room A"}, headers=admin)
    assert customer.status_code == service.status_code == resource.status_code == 201
    return {"customer": customer.json()["id"], "service": service.json()["id"], "resource": resource.json()["id"]}


def booking(catalogue, start=START, **overrides):
    body = {
        "customer_id": catalogue["customer"],
        "service_id": catalogue["service"],
        "resource_id": catalogue["resource"],
        "start_time": start,
    }
    body.update(overrides)
    return body


# ----------------------------------------------------------------- authentication
def test_protected_endpoints_reject_anonymous_requests(client):
    for method, path in [("get", "/customers"), ("get", "/appointments"), ("post", "/appointments")]:
        assert getattr(client, method)(path).status_code == 401


def test_login_rejects_wrong_password_and_unknown_user(client, admin):
    assert client.post("/auth/login", json={"username": "admin", "password": "nope-nope"}).status_code == 401
    assert client.post("/auth/login", json={"username": "ghost", "password": "nope-nope"}).status_code == 401


def test_invalid_token_is_rejected(client):
    assert client.get("/customers", headers={"Authorization": "Bearer not-a-token"}).status_code == 401


def test_staff_cannot_manage_the_catalogue_or_users(client, staff):
    assert client.post("/services", json={"name": "X", "duration_minutes": 30}, headers=staff).status_code == 403
    assert client.post("/resources", json={"name": "X"}, headers=staff).status_code == 403
    body = {"username": "new", "email": "new@example.com", "password": "another-pass1"}
    assert client.post("/users", json=body, headers=staff).status_code == 403


def test_admin_can_create_users(client, admin):
    body = {"username": "new", "email": "new@example.com", "password": "another-pass1"}
    response = client.post("/users", json=body, headers=admin)
    assert response.status_code == 201
    assert "password" not in response.json() and "password_hash" not in response.json()
    assert client.post("/users", json=body, headers=admin).status_code == 409


# --------------------------------------------------------------------- customers
def test_customer_crud_and_validation(client, staff):
    created = client.post("/customers", json={"name": " Ana Ruiz ", "phone": "+34 600 111 222"}, headers=staff)
    assert created.status_code == 201
    assert created.json()["name"] == "Ana Ruiz" and created.json()["phone"] == "+34600111222"
    customer_id = created.json()["id"]

    assert client.post("/customers", json={"name": "No contact"}, headers=staff).status_code == 422
    assert client.post("/customers", json={"name": "Bad", "email": "nope"}, headers=staff).status_code == 422

    updated = client.put(f"/customers/{customer_id}", json={"name": "Ana R.", "email": "ana@example.com"}, headers=staff)
    assert updated.status_code == 200 and updated.json()["email"] == "ana@example.com"
    assert client.get("/customers", params={"q": "ana"}, headers=staff).json()[0]["id"] == customer_id
    assert client.delete(f"/customers/{customer_id}", headers=staff).status_code == 204
    assert client.get(f"/customers/{customer_id}", headers=staff).status_code == 404


def test_duplicate_customer_email_is_rejected(client, staff):
    body = {"name": "A", "email": "dup@example.com"}
    assert client.post("/customers", json=body, headers=staff).status_code == 201
    assert client.post("/customers", json={"name": "B", "email": "DUP@example.com"}, headers=staff).status_code == 409


def test_customer_with_appointments_cannot_be_deleted(client, staff, catalogue):
    assert client.post("/appointments", json=booking(catalogue), headers=staff).status_code == 201
    response = client.delete(f"/customers/{catalogue['customer']}", headers=staff)
    assert response.status_code == 409
    assert client.get(f"/customers/{catalogue['customer']}", headers=staff).status_code == 200


# ------------------------------------------------------------ services & resources
def test_service_in_use_is_deactivated_instead_of_deleted(client, admin, catalogue):
    client.post("/appointments", json=booking(catalogue), headers=admin)
    response = client.delete(f"/services/{catalogue['service']}", headers=admin)
    assert response.json() == {"outcome": "deactivated"}
    assert client.get(f"/services/{catalogue['service']}", headers=admin).json()["active"] is False
    again = client.post("/appointments", json=booking(catalogue, start="2030-01-08T09:00:00+00:00"), headers=admin)
    assert again.status_code == 422


def test_unused_service_is_deleted(client, admin):
    created = client.post("/services", json={"name": "Temp", "duration_minutes": 15}, headers=admin).json()
    assert client.delete(f"/services/{created['id']}", headers=admin).json() == {"outcome": "deleted"}
    assert client.get(f"/services/{created['id']}", headers=admin).status_code == 404


def test_service_duration_limits(client, admin):
    assert client.post("/services", json={"name": "Zero", "duration_minutes": 0}, headers=admin).status_code == 422
    assert client.post("/services", json={"name": "Huge", "duration_minutes": 999}, headers=admin).status_code == 422


# ------------------------------------------------------------------ appointments
def test_create_appointment_derives_end_time(client, staff, catalogue):
    response = client.post("/appointments", json=booking(catalogue), headers=staff)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "confirmed"
    assert body["start_time"].startswith("2030-01-07T09:00:00")
    assert body["end_time"].startswith("2030-01-07T09:30:00")


def test_overlap_is_rejected_with_409_but_back_to_back_is_accepted(client, staff, catalogue):
    assert client.post("/appointments", json=booking(catalogue), headers=staff).status_code == 201
    overlap = client.post("/appointments", json=booking(catalogue, start="2030-01-07T09:15:00+00:00"), headers=staff)
    assert overlap.status_code == 409
    adjacent = client.post("/appointments", json=booking(catalogue, start="2030-01-07T09:30:00+00:00"), headers=staff)
    assert adjacent.status_code == 201


def test_offset_times_are_compared_in_utc(client, staff, catalogue):
    client.post("/appointments", json=booking(catalogue), headers=staff)  # 09:00Z
    same_instant = booking(catalogue, start="2030-01-07T10:00:00+01:00")  # also 09:00Z
    assert client.post("/appointments", json=same_instant, headers=staff).status_code == 409


def test_naive_datetime_and_unknown_references_are_rejected(client, staff, catalogue):
    assert client.post("/appointments", json=booking(catalogue, start="2030-01-07T09:00:00"), headers=staff).status_code == 422
    assert client.post("/appointments", json=booking(catalogue, customer_id=999), headers=staff).status_code == 404


def test_cancel_frees_the_slot_and_cancelled_cannot_be_changed(client, staff, catalogue):
    first = client.post("/appointments", json=booking(catalogue), headers=staff).json()
    cancelled = client.patch(f"/appointments/{first['id']}/cancel", headers=staff)
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "cancelled"
    assert client.post("/appointments", json=booking(catalogue), headers=staff).status_code == 201
    assert client.put(f"/appointments/{first['id']}", json={"start_time": START}, headers=staff).status_code == 422
    assert client.patch(f"/appointments/{first['id']}/cancel", headers=staff).status_code == 409


def test_modify_checks_availability_but_not_against_itself(client, staff, catalogue):
    first = client.post("/appointments", json=booking(catalogue), headers=staff).json()
    second = client.post("/appointments", json=booking(catalogue, start="2030-01-07T11:00:00+00:00"), headers=staff).json()
    same = client.put(f"/appointments/{first['id']}", json={"start_time": "2030-01-07T09:10:00+00:00"}, headers=staff)
    assert same.status_code == 200 and same.json()["end_time"].startswith("2030-01-07T09:40:00")
    clash = client.put(f"/appointments/{second['id']}", json={"start_time": "2030-01-07T09:20:00+00:00"}, headers=staff)
    assert clash.status_code == 409
    unchanged = client.get(f"/appointments/{second['id']}", headers=staff).json()
    assert unchanged["start_time"].startswith("2030-01-07T11:00:00")


def test_search_by_date_range_customer_and_status(client, staff, catalogue):
    client.post("/appointments", json=booking(catalogue, start="2030-01-07T09:00:00+00:00"), headers=staff)
    later = client.post("/appointments", json=booking(catalogue, start="2030-01-09T09:00:00+00:00"), headers=staff).json()
    client.patch(f"/appointments/{later['id']}/cancel", headers=staff)

    day = client.get("/appointments", params={"date_from": "2030-01-07T00:00:00+00:00", "date_to": "2030-01-08T00:00:00+00:00"}, headers=staff)
    assert [a["start_time"][:10] for a in day.json()] == ["2030-01-07"]
    assert len(client.get("/appointments", params={"customer_id": catalogue["customer"]}, headers=staff).json()) == 2
    assert len(client.get("/appointments", params={"status": "cancelled"}, headers=staff).json()) == 1
    assert client.get("/appointments", params={"date_from": "2030-01-08T00:00:00+00:00", "date_to": "2030-01-07T00:00:00+00:00"}, headers=staff).status_code == 422
