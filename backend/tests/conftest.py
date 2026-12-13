import pytest

from app import stats


@pytest.fixture(autouse=True)
def private_stats_db(tmp_path, monkeypatch):
    """Every test gets its own empty statistics database, never the real one in backend/data/."""
    monkeypatch.setattr(stats, "DB_PATH", tmp_path / "stats.db")
