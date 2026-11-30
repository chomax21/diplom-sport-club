from datetime import UTC, datetime, timedelta

from httpx import AsyncClient


def _as_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


async def _create_trainer(
    client: AsyncClient,
    admin_token: str,
    auth_headers,
    *,
    email: str,
    full_name: str,
) -> str:
    response = await client.post(
        "/api/v1/users",
        json={
            "email": email,
            "password": "Trainer12345",
            "full_name": full_name,
            "role": "trainer",
        },
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 201, response.text

    response = await client.get(
        "/api/v1/trainers",
        params={"search": email},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert len(items) == 1
    return items[0]["id"]


async def _create_room(
    client: AsyncClient,
    admin_token: str,
    auth_headers,
    *,
    name: str,
) -> str:
    response = await client.post(
        "/api/v1/rooms",
        json={"name": name, "capacity": 10},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def _create_session(
    client: AsyncClient,
    admin_token: str,
    auth_headers,
    *,
    title: str,
    trainer_id: str,
    room_id: str,
    starts_at: datetime,
    capacity: int,
) -> dict:
    response = await client.post(
        "/api/v1/sessions",
        json={
            "title": title,
            "trainer_id": trainer_id,
            "room_id": room_id,
            "starts_at": starts_at.isoformat(),
            "ends_at": (starts_at + timedelta(hours=1)).isoformat(),
            "capacity": capacity,
        },
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 201, response.text
    return response.json()


async def _register_client(
    client: AsyncClient,
    *,
    email: str,
    full_name: str,
) -> str:
    password = "Client12345"
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": full_name},
    )
    assert response.status_code == 201, response.text
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    return login.json()["access_token"]


async def _purchase_membership(
    client: AsyncClient,
    auth_headers,
    *,
    token: str,
    membership_type_id: str,
) -> dict:
    response = await client.post(
        "/api/v1/memberships/purchase",
        json={"membership_type_id": membership_type_id},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return response.json()


async def test_session_overlap_is_rejected(
    client: AsyncClient,
    admin_token: str,
    auth_headers,
    training_session: dict,
    room: dict,
) -> None:
    starts_at = _as_datetime(training_session["starts_at"]) + timedelta(minutes=30)
    response = await client.post(
        "/api/v1/sessions",
        json={
            "title": "Пересекающаяся тренировка",
            "trainer_id": training_session["trainer_id"],
            "room_id": room["id"],
            "starts_at": starts_at.isoformat(),
            "ends_at": (starts_at + timedelta(minutes=60)).isoformat(),
            "capacity": 5,
        },
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 409


async def test_enrollment_attendance_and_visit_deduction(
    client: AsyncClient,
    client_token: str,
    trainer_token: str,
    auth_headers,
    training_session: dict,
    purchase: dict,
) -> None:
    headers = auth_headers(client_token)
    response = await client.post(
        f"/api/v1/sessions/{training_session['id']}/enrollments",
        json={},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    enrollment = response.json()
    assert enrollment["status"] == "active"
    assert enrollment["is_attended"] is False

    duplicate = await client.post(
        f"/api/v1/sessions/{training_session['id']}/enrollments",
        json={},
        headers=headers,
    )
    assert duplicate.status_code == 409

    response = await client.get(
        f"/api/v1/sessions/{training_session['id']}/enrollments",
        headers=auth_headers(trainer_token),
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1

    response = await client.post(
        f"/api/v1/enrollments/{enrollment['id']}/attend",
        json={"note": "Был на тренировке"},
        headers=auth_headers(trainer_token),
    )
    assert response.status_code == 200, response.text
    attended = response.json()
    assert attended["status"] == "attended"
    assert attended["is_attended"] is True

    response = await client.get(
        "/api/v1/memberships",
        headers=headers,
    )
    assert response.status_code == 200
    membership = response.json()["items"][0]
    assert membership["visits_left"] == 11


async def test_capacity_limit(
    client: AsyncClient,
    client_token: str,
    admin_token: str,
    auth_headers,
    room: dict,
    trainer_profile,
    purchase: dict,
) -> None:
    starts_at = (datetime.now(UTC) + timedelta(days=2)).replace(
        hour=12, minute=0, second=0, microsecond=0
    )
    response = await client.post(
        "/api/v1/sessions",
        json={
            "title": "Тренировка на одного",
            "trainer_id": str(trainer_profile.id),
            "room_id": room["id"],
            "starts_at": starts_at.isoformat(),
            "ends_at": (starts_at + timedelta(hours=1)).isoformat(),
            "capacity": 1,
        },
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 201
    session_id = response.json()["id"]

    first = await client.post(
        f"/api/v1/sessions/{session_id}/enrollments",
        json={},
        headers=auth_headers(client_token),
    )
    assert first.status_code == 201

    registration = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "second.client@example.com",
            "password": "Client12345",
            "full_name": "Второй Клиент",
        },
    )
    assert registration.status_code == 201
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "second.client@example.com", "password": "Client12345"},
    )
    second_token = login.json()["access_token"]

    second = await client.post(
        f"/api/v1/sessions/{session_id}/enrollments",
        json={},
        headers=auth_headers(second_token),
    )
    assert second.status_code == 409


async def test_enrollment_without_membership_is_rejected(
    client: AsyncClient,
    client_token: str,
    auth_headers,
    training_session: dict,
) -> None:
    response = await client.post(
        f"/api/v1/sessions/{training_session['id']}/enrollments",
        json={},
        headers=auth_headers(client_token),
    )
    assert response.status_code == 409
    assert "абонемент" in response.json()["detail"].lower()


async def test_client_cannot_create_session(
    client: AsyncClient,
    client_token: str,
    auth_headers,
    room: dict,
    trainer_profile,
) -> None:
    starts_at = datetime.now(UTC) + timedelta(days=3)
    response = await client.post(
        "/api/v1/sessions",
        json={
            "title": "Чужая тренировка",
            "trainer_id": str(trainer_profile.id),
            "room_id": room["id"],
            "starts_at": starts_at.isoformat(),
            "ends_at": (starts_at + timedelta(hours=1)).isoformat(),
            "capacity": 5,
        },
        headers=auth_headers(client_token),
    )
    assert response.status_code == 403


async def test_room_overlap_is_rejected(
    client: AsyncClient,
    admin_token: str,
    auth_headers,
    training_session: dict,
    room: dict,
) -> None:
    second_trainer_id = await _create_trainer(
        client,
        admin_token,
        auth_headers,
        email="room-conflict.trainer@example.com",
        full_name="Второй Тренер",
    )
    starts_at = _as_datetime(training_session["starts_at"]) + timedelta(minutes=30)

    response = await client.post(
        "/api/v1/sessions",
        json={
            "title": "Тренировка в занятом зале",
            "trainer_id": second_trainer_id,
            "room_id": room["id"],
            "starts_at": starts_at.isoformat(),
            "ends_at": (starts_at + timedelta(hours=1)).isoformat(),
            "capacity": 5,
        },
        headers=auth_headers(admin_token),
    )

    assert response.status_code == 409
    assert "зал" in response.json()["detail"].lower()


async def test_client_overlapping_enrollment_is_rejected(
    client: AsyncClient,
    client_token: str,
    admin_token: str,
    auth_headers,
    training_session: dict,
    purchase: dict,
) -> None:
    second_trainer_id = await _create_trainer(
        client,
        admin_token,
        auth_headers,
        email="overlap.trainer@example.com",
        full_name="Тренер Пересечений",
    )
    second_room_id = await _create_room(
        client,
        admin_token,
        auth_headers,
        name="Зал для пересечений",
    )
    starts_at = _as_datetime(training_session["starts_at"]) + timedelta(minutes=30)
    second_session = await _create_session(
        client,
        admin_token,
        auth_headers,
        title="Пересекающаяся тренировка",
        trainer_id=second_trainer_id,
        room_id=second_room_id,
        starts_at=starts_at,
        capacity=5,
    )

    headers = auth_headers(client_token)
    first = await client.post(
        f"/api/v1/sessions/{training_session['id']}/enrollments",
        json={},
        headers=headers,
    )
    assert first.status_code == 201, first.text

    overlapping = await client.post(
        f"/api/v1/sessions/{second_session['id']}/enrollments",
        json={},
        headers=headers,
    )
    assert overlapping.status_code == 409
    assert "пересекающуюся" in overlapping.json()["detail"].lower()


async def test_capacity_cannot_be_reduced_below_active_enrollments(
    client: AsyncClient,
    client_token: str,
    admin_token: str,
    auth_headers,
    room: dict,
    trainer_profile,
    purchase: dict,
    membership_type: dict,
) -> None:
    starts_at = (datetime.now(UTC) + timedelta(days=2)).replace(
        hour=12, minute=0, second=0, microsecond=0
    )
    session = await _create_session(
        client,
        admin_token,
        auth_headers,
        title="Тренировка на двоих",
        trainer_id=str(trainer_profile.id),
        room_id=room["id"],
        starts_at=starts_at,
        capacity=2,
    )

    first = await client.post(
        f"/api/v1/sessions/{session['id']}/enrollments",
        json={},
        headers=auth_headers(client_token),
    )
    assert first.status_code == 201, first.text

    second_token = await _register_client(
        client,
        email="capacity.second@example.com",
        full_name="Второй Клиент",
    )
    await _purchase_membership(
        client,
        auth_headers,
        token=second_token,
        membership_type_id=membership_type["id"],
    )
    second = await client.post(
        f"/api/v1/sessions/{session['id']}/enrollments",
        json={},
        headers=auth_headers(second_token),
    )
    assert second.status_code == 201, second.text

    response = await client.patch(
        f"/api/v1/sessions/{session['id']}",
        json={"capacity": 1},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 409
    assert "ниже числа записанных" in response.json()["detail"].lower()

    response = await client.get(
        f"/api/v1/sessions/{session['id']}",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert response.json()["capacity"] == 2


async def test_cancelled_enrollment_frees_capacity(
    client: AsyncClient,
    client_token: str,
    admin_token: str,
    auth_headers,
    room: dict,
    trainer_profile,
    purchase: dict,
    membership_type: dict,
) -> None:
    starts_at = (datetime.now(UTC) + timedelta(days=2)).replace(
        hour=14, minute=0, second=0, microsecond=0
    )
    session = await _create_session(
        client,
        admin_token,
        auth_headers,
        title="Тренировка на одного",
        trainer_id=str(trainer_profile.id),
        room_id=room["id"],
        starts_at=starts_at,
        capacity=1,
    )

    first = await client.post(
        f"/api/v1/sessions/{session['id']}/enrollments",
        json={},
        headers=auth_headers(client_token),
    )
    assert first.status_code == 201, first.text
    enrollment_id = first.json()["id"]

    cancelled = await client.delete(
        f"/api/v1/enrollments/{enrollment_id}",
        headers=auth_headers(client_token),
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "cancelled"

    second_token = await _register_client(
        client,
        email="cancelled.second@example.com",
        full_name="Третий Клиент",
    )
    await _purchase_membership(
        client,
        auth_headers,
        token=second_token,
        membership_type_id=membership_type["id"],
    )
    second = await client.post(
        f"/api/v1/sessions/{session['id']}/enrollments",
        json={},
        headers=auth_headers(second_token),
    )
    assert second.status_code == 201, second.text

    response = await client.get(
        f"/api/v1/sessions/{session['id']}",
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert response.json()["enrolled_count"] == 1
    assert response.json()["available_slots"] == 0


async def test_room_capacity_cannot_drop_below_future_sessions(
    client: AsyncClient,
    admin_token: str,
    auth_headers,
    room: dict,
    training_session: dict,
) -> None:
    response = await client.patch(
        f"/api/v1/rooms/{room['id']}",
        json={"capacity": 4},
        headers=auth_headers(admin_token),
    )

    assert response.status_code == 409
    assert "будущих тренировок" in response.json()["detail"].lower()
