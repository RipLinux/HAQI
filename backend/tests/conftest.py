"""Use a disposable, explicitly configured SQLite database for backend tests."""

import gc
import os
import tempfile
from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest

_TEST_DATABASE_DIRECTORY = tempfile.TemporaryDirectory(prefix="haqi-pytest-")
_BACKEND_ROOT = Path(__file__).resolve().parents[1]
_DATABASE_PATH = (Path(_TEST_DATABASE_DIRECTORY.name) / "haqi.db").as_posix()

os.environ["DATABASE_URL"] = f"sqlite:///{_DATABASE_PATH}"
os.environ["ENVIRONMENT"] = "test"
os.environ["CORS_ORIGINS"] = "http://testserver,http://localhost:5173"
os.environ["ANONYMOUS_COOKIE_SECURE"] = "false"

_alembic_config = Config(str(_BACKEND_ROOT / "alembic.ini"))
command.upgrade(_alembic_config, "head")

from app.database import db_manager  # noqa: E402
from app.db.session import engine  # noqa: E402

db_manager.seed_initial_data()


def pytest_configure(config) -> None:
    config.pluginmanager.register(_TemporaryDatabaseCleanup(), "haqi-temp-db-cleanup")


class _TemporaryDatabaseCleanup:
    @pytest.hookimpl(trylast=True)
    def pytest_sessionfinish(self, session, exitstatus) -> None:
        del session, exitstatus
        engine.dispose()
        gc.collect()
        _TEST_DATABASE_DIRECTORY.cleanup()
