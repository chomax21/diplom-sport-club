from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import get_db
from app.core.security import hash_password
from app.main import app
from app.models import Base, ClientProfile, TrainerProfile, User, UserRole

TEST_POSTGRES_URL = os.getenv("TEST_POSTGRES_URL")
PASSWORD = "Password123"

pytestmark = pytest.mark.skipif(
    not TEST_POSTGRES_URL,
    reason="TEST_POSTGRES_URL не задан: тест на PostgreSQL пропущен",
)


@pytest_asyncio.fixture
async def pg_engine() -> AsyncIterator:
    assert TEST_POSTGRES_URL is not None
    if "test" not in TEST_POSTGRES_URL.lower():
        pytest.skip("TEST_POSTGRES_URL должен указывать на тестовую БД")

    engine = create_async_engine(TEST_POSTGRES_URL, pool_pre_ping=True)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def pg_session_factory(pg_engine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(pg_engine, expire_on_commit=False, autoflush=False)


@pytest_asyncio.fixture
async def pg_client(
    pg_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncClient]:
    async def override_get_db() -> AsyncIterator[AsyncSession]:
        async with pg_session_factory() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
    app.dependency_overrides.clear()


async def _create_user(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    email: str,
    full_name: str,
    role: UserRole,
) -> User:
    async with session_factory() as db:
        user = User(
            email=email,
            hashed_password=hash_password(PASSWORD),
            full_name=full_name,
            role=role,
        )
        db.add(user)
        await db.flush()
        if role == UserRole.CLIENT:
            db.add(ClientProfile(user_id=user.id))
        elif role == UserRole.TRAINER:
            db.add(TrainerProfile(user_id=user.id))
        await db.commit()
        await db.refresh(user)
        return user


async def _login(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_parallel_enrollments_do_not_exceed_capacity(
    pg_client: AsyncClient,
    pg_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await _create_user(
        pg_session_factory,
        email="race.admin@example.com",
        full_name="Администратор гонки",
        role=UserRole.ADMIN,
    )
    trainer = await _create_user(
        pg_session_factory,
        email="race.trainer@example.com",
        full_name="Тренер гонки",
        role=UserRole.TRAINER,
    )
    await _create_user(
        pg_session_factory,
        email="race.client1@example.com",
        full_name="Клиент гонки 1",
        role=UserRole.CLIENT,
    )
    await _create_user(
        pg_session_factory,
        email="race.client2@example.com",
        full_name="Клиент гонки 2",
        role=UserRole.CLIENT,
    )

    admin_token = await _login(pg_client, "race.admin@example.com")
    client1_token = await _login(pg_client, "race.client1@example.com")
    client2_token = await _login(pg_client, "race.client2@example.com")

    trainers = await pg_client.get(
        "/api/v1/trainers",
        params={"search": trainer.email},
        headers=_headers(admin_token),
    )
    assert trainers.status_code == 200, trainers.text
    trainer_id = trainers.json()["items"][0]["id"]

    room = await pg_client.post(
        "/api/v1/rooms",
        json={"name": "Зал гонки", "capacity": 10},
        headers=_headers(admin_token),
    )
    assert room.status_code == 201, room.text

    membership_type = await pg_client.post(
        "/api/v1/membership-types",
        json={
            "name": "Абонемент гонки",
            "price": "1000.00",
            "duration_days": 30,
            "visits_limit": 10,
        },
        headers=_headers(admin_token),
    )
    assert membership_type.status_code == 201, membership_type.text
    membership_type_id = membership_type.json()["id"]

    for token in (client1_token, client2_token):
        purchase = await pg_client.post(
            "/api/v1/memberships/purchase",
            json={"membership_type_id": membership_type_id},
            headers=_headers(token),
        )
        assert purchase.status_code == 201, purchase.text

    starts_at = (datetime.now(UTC) + timedelta(days=2)).replace(
        hour=10, minute=0, second=0, microsecond=0
    )
    session = await pg_client.post(
        "/api/v1/sessions",
        json={
            "title": "Тренировка на одно место",
            "trainer_id": trainer_id,
            "room_id": room.json()["id"],
            "starts_at": starts_at.isoformat(),
            "ends_at": (starts_at + timedelta(hours=1)).isoformat(),
            "capacity": 1,
        },
        headers=_headers(admin_token),
    )
    assert session.status_code == 201, session.text
    session_id = session.json()["id"]

    responses = await asyncio.gather(
        pg_client.post(
            f"/api/v1/sessions/{session_id}/enrollments",
            json={},
            headers=_headers(client1_token),
        ),
        pg_client.post(
            f"/api/v1/sessions/{session_id}/enrollments",
            json={},
            headers=_headers(client2_token),
        ),
    )

    assert sorted(response.status_code for response in responses) == [201, 409], [
        response.text for response in responses
    ]

    check = await pg_client.get(
        f"/api/v1/sessions/{session_id}",
        headers=_headers(admin_token),
    )
    assert check.status_code == 200, check.text
    assert check.json()["enrolled_count"] == 1
    assert check.json()["available_slots"] == 0
