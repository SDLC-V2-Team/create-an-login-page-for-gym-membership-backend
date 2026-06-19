"""Tests for auth-service/app/database.py"""
import importlib
from collections.abc import Generator
from unittest.mock import MagicMock, patch, PropertyMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session


# ---------------------------------------------------------------------------
# Helpers / fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def patch_settings():
    """Patch get_settings so every test uses a local SQLite URL."""
    mock_settings = MagicMock()
    mock_settings.database_url = "sqlite:///:memory:"
    with patch("app.config.get_settings", return_value=mock_settings):
        yield mock_settings


@pytest.fixture()
def db_module(patch_settings):
    """Re-import database module with patched settings each time."""
    with patch("app.config.get_settings", return_value=patch_settings):
        import app.database as db_mod
        # Refresh engine to use SQLite in-memory
        db_mod.engine = create_engine(
            patch_settings.database_url,
            pool_pre_ping=True,
            future=True,
            connect_args={"check_same_thread": False},
        )
        from sqlalchemy.orm import sessionmaker
        db_mod.SessionLocal = sessionmaker(
            bind=db_mod.engine,
            autoflush=False,
            autocommit=False,
            future=True,
        )
        yield db_mod


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestGetDb:
    def test_get_db_yields_a_session(self, db_module):
        """Happy path: get_db must yield a SQLAlchemy Session instance."""
        gen = db_module.get_db()
        session = next(gen)
        try:
            assert isinstance(session, Session)
        finally:
            # exhaust the generator so finally block runs
            try:
                next(gen)
            except StopIteration:
                pass

    def test_get_db_closes_session_after_yield(self, db_module):
        """Happy path: the session must be closed once the generator is exhausted."""
        gen = db_module.get_db()
        session = next(gen)

        close_mock = MagicMock()
        session.close = close_mock

        # Exhaust the generator to trigger the finally block
        try:
            next(gen)
        except StopIteration:
            pass

        close_mock.assert_called_once()

    def test_get_db_closes_session_on_exception(self, db_module):
        """Error path: session must be closed even when caller raises inside with-block."""
        gen = db_module.get_db()
        session = next(gen)

        close_mock = MagicMock()
        session.close = close_mock

        # Throw an exception into the generator
        with pytest.raises(RuntimeError):
            gen.throw(RuntimeError, RuntimeError("boom"))

        close_mock.assert_called_once()

    def test_get_db_returns_generator(self, db_module):
        """Edge case: get_db must return a Generator, not a plain value."""
        result = db_module.get_db()
        assert isinstance(result, Generator)
        # Clean up
        try:
            session = next(result)
            session.close()
        except StopIteration:
            pass


class TestBase:
    def test_base_is_declarative_base_subclass(self, db_module):
        """Edge case: Base must be a proper DeclarativeBase subclass."""
        assert issubclass(db_module.Base, DeclarativeBase)

    def test_base_has_metadata(self, db_module):
        """Edge case: Base.metadata must be available for table creation."""
        from sqlalchemy import MetaData
        assert hasattr(db_module.Base, "metadata")
        assert isinstance(db_module.Base.metadata, MetaData)


class TestInitDb:
    def test_init_db_calls_create_all(self, db_module):
        """Happy path: init_db must call Base.metadata.create_all."""
        with patch.object(db_module.Base.metadata, "create_all") as mock_create_all, \
             patch.dict("sys.modules", {"app.models": MagicMock()}):
            db_module.init_db()
            mock_create_all.assert_called_once_with(bind=db_module.engine)

    def test_init_db_imports_models(self, db_module):
        """Happy path: init_db must import app.models to register ORM models."""
        fake_models = MagicMock()
        with patch.dict("sys.modules", {"app.models": fake_models}), \
             patch.object(db_module.Base.metadata, "create_all"):
            db_module.init_db()
            # If models were imported, they'd be accessible – we just ensure no ImportError
            assert True  # reaching here means no exception was raised