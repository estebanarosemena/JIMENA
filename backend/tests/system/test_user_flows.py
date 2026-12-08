"""System tests: complete user flows of Section 3 against the running server."""

import httpx

from tests.system.conftest import BASE_URL, Browser


def set_up_catalogue(admin: Browser) -> dict:
    service = admin.post("/api/services", json={"name": "Haircut", "duration_minutes": 30}).json()
    chair = admin.post("/api/resources", json={"name": "Chair 1"}).json()
    return {"service_id": service["id"], "resource_id": chair["id"]}


def test_receptionist_registers_customer_and_books_appointment(admin, receptionist):
    """ST-01: first booking of a new customer, from login to the daily agenda."""
    ids = set_up_catalogue(admin)
    customer = receptionist.post(
        "/api/customers", json={"name": "Carlos Ruiz", "phone": "+34 600 111 222"}
    )
    assert customer.status_code == 201
    assert [s["name"] for s in receptionist.get("/api/services").json()] == ["Haircut"]

    booked = receptionist.post(
        "/api/appointments",
        json={"customer_id": customer.json()["id"], **ids,
              "start_time": "2027-03-01T10:00:00+01:00"},
    )
    assert booked.status_code == 201
    assert booked.json()["start_time"].startswith("2027-03-01T09:00:00")  # stored in UTC

    agenda = receptionist.get(
        "/api/appointments",
        params={"date_from": "2027-03-01T00:00:00+01:00", "date_to": "2027-03-02T00:00:00+01:00"},
    ).json()
    assert [a["id"] for a in agenda] == [booked.json()["id"]]


def test_two_receptionists_compete_for_the_same_slot(admin, receptionist):
    """ST-02: the second receptionist is told the slot is taken and books the next one."""
    ids = set_up_catalogue(admin)
    customer = admin.post("/api/customers", json={"name": "Eva", "email": "eva@example.com"}).json()
    body = {"customer_id": customer["id"], **ids, "start_time": "2027-03-01T09:00:00+00:00"}

    assert admin.post("/api/appointments", json=body).status_code == 201
    refused = receptionist.post("/api/appointments", json=body)
    assert refused.status_code == 409
    assert "overlaps" in refused.json()["detail"]

    body["start_time"] = "2027-03-01T09:30:00+00:00"
    assert receptionist.post("/api/appointments", json=body).status_code == 201


def test_customer_reschedules_and_then_cancels(admin, receptionist):
    """ST-03: modify an appointment, then cancel it; both slots end up free."""
    ids = set_up_catalogue(admin)
    customer = receptionist.post("/api/customers", json={"name": "Iker", "email": "iker@x.com"})
    body = {"customer_id": customer.json()["id"], **ids, "start_time": "2027-03-02T09:00:00+00:00"}
    appointment = receptionist.post("/api/appointments", json=body).json()

    moved = receptionist.patch(
        f"/api/appointments/{appointment['id']}", json={"start_time": "2027-03-02T11:00:00+00:00"}
    )
    assert moved.status_code == 200
    assert receptionist.post("/api/appointments", json=body).status_code == 201  # 09:00 free

    cancelled = receptionist.post(f"/api/appointments/{appointment['id']}/cancel")
    assert cancelled.json()["status"] == "cancelled"
    body["start_time"] = "2027-03-02T11:00:00+00:00"
    assert receptionist.post("/api/appointments", json=body).status_code == 201  # 11:00 free


def test_administrator_retires_a_service_in_use(admin, receptionist):
    """ST-04: a service with history is hidden from new bookings but its appointments remain."""
    ids = set_up_catalogue(admin)
    customer = receptionist.post("/api/customers", json={"name": "Sara", "email": "sara@x.com"})
    body = {"customer_id": customer.json()["id"], **ids, "start_time": "2027-03-03T09:00:00+00:00"}
    appointment = receptionist.post("/api/appointments", json=body).json()

    assert admin.delete(f"/api/services/{ids['service_id']}").json() == {"outcome": "deactivated"}
    assert receptionist.get("/api/services").json() == []
    assert receptionist.get(f"/api/appointments/{appointment['id']}").status_code == 200
    body["start_time"] = "2027-03-03T12:00:00+00:00"
    assert receptionist.post("/api/appointments", json=body).status_code == 422


def test_access_control_across_roles(receptionist):
    """ST-05: anonymous users get 401; staff cannot reach administrator functions."""
    assert httpx.get(f"{BASE_URL}/api/appointments").status_code == 401
    assert receptionist.get("/api/users").status_code == 403
    assert receptionist.post("/api/resources", json={"name": "Room 9"}).status_code == 403
    assert receptionist.get("/api/auth/me").json()["role"] == "staff"
