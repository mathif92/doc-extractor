from types import SimpleNamespace

import pytest
from sqlalchemy import (
    CheckConstraint,
    Column,
    Integer,
    String,
    Table,
    UniqueConstraint,
    event,
    text,
)

from app.config import Settings
from app.db import Base, create_engine, create_sessionmaker, get_session


def _fake_request(session_factory: object) -> object:
    # get_session only touches request.app.state.sessionmaker.
    return SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(sessionmaker=session_factory)))


def test_naming_convention_names_constraints() -> None:
    table = Table(
        "_naming_check",
        Base.metadata,
        Column("id", Integer, primary_key=True),
        Column("code", String(8)),
        UniqueConstraint("code"),
        CheckConstraint("id > 0", name="positive"),
    )
    try:
        assert table.primary_key.name == "pk__naming_check"
        unique = next(c for c in table.constraints if isinstance(c, UniqueConstraint))
        check = next(c for c in table.constraints if isinstance(c, CheckConstraint))
        assert unique.name == "uq__naming_check_code"
        assert check.name == "ck__naming_check_positive"
    finally:
        Base.metadata.remove(table)


async def test_session_does_not_expire_on_commit(settings: Settings) -> None:
    engine = create_engine(settings)
    session_factory = create_sessionmaker(engine)
    async with session_factory() as session:
        assert session.sync_session.expire_on_commit is False
    await engine.dispose()


async def test_get_session_yields_working_session(settings: Settings) -> None:
    engine = create_engine(settings)
    generator = get_session(_fake_request(create_sessionmaker(engine)))  # type: ignore[arg-type]

    session = await anext(generator)
    result = await session.execute(text("SELECT 1"))
    assert result.scalar_one() == 1
    await generator.aclose()
    await engine.dispose()


async def test_get_session_rolls_back_when_handler_raises(settings: Settings) -> None:
    engine = create_engine(settings)
    rollbacks: list[object] = []

    def _count_rollback(conn: object) -> None:
        rollbacks.append(conn)

    event.listen(engine.sync_engine, "rollback", _count_rollback)
    generator = get_session(_fake_request(create_sessionmaker(engine)))  # type: ignore[arg-type]

    session = await anext(generator)
    await session.execute(text("SELECT 1"))  # starts a transaction
    with pytest.raises(RuntimeError, match="boom"):
        await generator.athrow(RuntimeError("boom"))

    assert len(rollbacks) == 1
    await engine.dispose()
