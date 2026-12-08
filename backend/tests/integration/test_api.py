"""Integration tests: HTTP API + services + repositories + real PostgreSQL."""

from tests.integration.conftest import auth_header, create_user

NINE = "2027-01-07T09:00:00+00:00"
NINE_FIFTEEN = "2027-01-07T09:15:00+00:00"
TEN = "2027-01-07T10:00:00+00:00"


def book(client, headers, catalogue, start=NINE, **overrides):
    body = {
        "customer_id": catalogue["customer_id"],
        "service_id": catalogue["service_id"],
        "resource_id": catalogue["resource_id"],
        "start_time": start,
    }
    body.update(overrides)
    return client.post("/api/appointments", json=body, headers=headers)


# --------------------------------------------------------------- authentication


def test_login_with_valid_credentials_returns_token(client):
    create_user("maria", "staff")
    response = client.post("/api/auth/login", json={"username": "MARIA", "password": "password123"})
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


def test_login_with_wrong_password_returns_401(client):
    create_user("maria", "staff")
    response = client.post("/api/auth/login", json={"username": "maria", "password": "nope"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect username or password."


def test_request_without_token_returns_401(client):
    assert client.get("/api/customers").status_code == 401


def test_staff_cannot_create_services(client, staff):
    response = client.post(
        "/api/services", json={"name": "Massage", "duration_minutes": 60}, headers=staff
    )
    assert response.status_code == 403


# --------------------------------------------------------------- customers and services


def test_customer_without_email_or_phone_is_rejected(client, staff):
    response = client.post("/api/customers", json={"name": "No contact"}, headers=staff)
    assert response.status_code == 422


def test_duplicate_customer_email_returns_409(client, staff):
    body = {"name": "Ana", "email": "ana@example.com"}
    assert client.post("/api/customers", json=body, headers=staff).status_code == 201
    body["email"] = "ANA@example.com"
    assert client.post("/api/customers", json=body, headers=staff).status_code == 409


def test_customer_with_appointments_cannot_be_deleted(client, staff, catalogue):
    assert book(client, staff, catalogue).status_code == 201
    response = client.delete(f"/api/customers/{catalogue['customer_id']}", headers=staff)
    assert response.status_code == 409


def test_service_with_appointments_is_deactivated_not_deleted(client, admin, catalogue):
    assert book(client, admin, catalogue).status_code == 201
    response = client.delete(f"/api/services/{catalogue['service_id']}", headers=admin)
    assert response.json() == {"outcome": "deactivated"}
    assert book(client, admin, catalogue, start=TEN).status_code == 422


# --------------------------------------------------------------- appointments


def test_appointment_is_created_with_computed_end_time(client, staff, catalogue):
    response = book(client, staff, catalogue)
    assert response.status_code == 201
    body = response.json()
    assert body["end_time"].startswith("2027-01-07T09:30:00")
    assert body["status"] == "confirmed"


def test_overlapping_appointment_returns_409(client, staff, catalogue):
    book(client, staff, catalogue)
    response = book(client, staff, catalogue, start=NINE_FIFTEEN)
    assert response.status_code == 409
    assert "overlaps" in response.json()["detail"]


def test_unknown_customer_returns_404(client, staff, catalogue):
    assert book(client, staff, catalogue, customer_id=9999).status_code == 404


def test_date_time_without_offset_is_rejected(client, staff, catalogue):
    assert book(client, staff, catalogue, start="2027-01-07T09:00:00").status_code == 422


def test_client_cannot_send_end_time(client, staff, catalogue):
    response = book(client, staff, catalogue, end_time="2027-01-07T12:00:00+00:00")
    assert response.status_code == 422


def test_cancellation_frees_the_slot(client, staff, catalogue):
    first = book(client, staff, catalogue).json()
    cancelled = client.post(f"/api/appointments/{first['id']}/cancel", headers=staff)
    assert cancelled.json()["status"] == "cancelled"
    assert book(client, staff, catalogue).status_code == 201


def test_modification_checks_availability_excluding_itself(client, staff, catalogue):
    first = book(client, staff, catalogue).json()
    second = book(client, staff, catalogue, start=TEN).json()
    moved = client.patch(
        f"/api/appointments/{first['id']}", json={"start_time": NINE_FIFTEEN}, headers=staff
    )
    assert moved.status_code == 200
    clash = client.patch(
        f"/api/appointments/{second['id']}", json={"start_time": NINE}, headers=staff
    )
    assert clash.status_code == 409


def test_cancelled_appointment_cannot_be_modified(client, staff, catalogue):
    first = book(client, staff, catalogue).json()
    client.post(f"/api/appointments/{first['id']}/cancel", headers=staff)
    response = client.patch(
        f"/api/appointments/{first['id']}", json={"start_time": TEN}, headers=staff
    )
    assert response.status_code == 422


def test_search_filters_by_date_resource_and_status(client, staff, catalogue):
    book(client, staff, catalogue)
    book(client, staff, catalogue, resource_id=catalogue["other_resource_id"])
    late = book(client, staff, catalogue, start="2027-01-08T09:00:00+00:00").json()
    client.post(f"/api/appointments/{late['id']}/cancel", headers=staff)

    day = {"date_from": "2027-01-07T00:00:00+00:00", "date_to": "2027-01-08T00:00:00+00:00"}
    assert len(client.get("/api/appointments", params=day, headers=staff).json()) == 2
    one_chair = {**day, "resource_id": catalogue["resource_id"]}
    assert len(client.get("/api/appointments", params=one_chair, headers=staff).json()) == 1
    cancelled = client.get("/api/appointments", params={"status": "cancelled"}, headers=staff)
    assert [a["id"] for a in cancelled.json()] == [late["id"]]


def test_admin_can_create_staff_account_and_it_can_log_in(client, admin):
    response = client.post(
        "/api/users",
        json={"username": "pablo", "email": "pablo@example.com", "password": "longpass1"},
        headers=admin,
    )
    assert response.status_code == 201
    assert "password_hash" not in response.json()
    assert auth_header(client, "pablo", "longpass1")
