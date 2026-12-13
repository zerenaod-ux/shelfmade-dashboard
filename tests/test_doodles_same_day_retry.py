"""2026-12-09: Kaggle queue limit and the same-day retry run."""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "doodles_engine"))
import gh_doodles


def test_retry_runs_only_after_a_failed_kaggle_stage_today(tmp_path, monkeypatch):
    k = tmp_path / "kaggle-status.json"
    monkeypatch.setattr(gh_doodles, "KSTAT", k)
    k.write_text(json.dumps({"at": "2026-12-09T08:28:37Z", "ok": False, "fails_in_row": 1}))
    assert gh_doodles.retry_needed("2026-12-09")
    k.write_text(json.dumps({"at": "2026-12-09T08:28:37Z", "ok": True, "fails_in_row": 0}))
    assert not gh_doodles.retry_needed("2026-12-09")
    k.write_text(json.dumps({"at": "2026-12-08T08:28:37Z", "ok": False, "fails_in_row": 1}))
    assert gh_doodles.retry_needed("2026-12-09")  # no attempt today: the morning run never happened
    k.write_text(json.dumps({"at": "2026-12-11T00:54:45Z", "ok": True, "fails_in_row": 0}))
    assert gh_doodles.retry_needed("2026-12-11")  # last attempt was before the 07:37 UTC morning slot
    k.write_text(json.dumps({"at": "2026-12-11T08:40:00Z", "ok": True, "fails_in_row": 0}))
    assert not gh_doodles.retry_needed("2026-12-11")  # the morning attempt ran and worked
    k.write_text(json.dumps({"at": "2026-12-11T09:25:40Z", "ok": True, "fails_in_row": 0, "made": 0}))
    assert gh_doodles.retry_needed("2026-12-11")  # Kaggle worked but every story was held: try again
    k.write_text(json.dumps({"at": "2026-12-11T09:25:40Z", "ok": True, "fails_in_row": 0, "made": 2}))
    assert not gh_doodles.retry_needed("2026-12-11")


def test_queue_limit_is_in_the_wait_loop():
    src = (Path(__file__).resolve().parents[1] / "doodles_engine/kaggle_make.py").read_text()
    assert "DOODLES_QUEUE_LIMIT_MIN" in src and "kernel queued too long" in src


def test_story_over_the_word_limit_is_skipped_not_fatal(tmp_path, monkeypatch):
    """2026-12-11: a 92-word story crashed the run after MAX_WORDS became 85."""
    import dialogue_quality
    good = {"id": "ok", "style": "v2", "dialogue_policy": dialogue_quality.POLICY, "place": "a kitchen"}
    bad = {"id": "long", "style": "v2", "dialogue_policy": dialogue_quality.POLICY, "place": "a park"}
    pool = tmp_path / "pool.json"; pool.write_text(json.dumps([bad, good]))
    used = tmp_path / "used.json"; used.write_text("[]")
    monkeypatch.setattr(gh_doodles, "POOL", pool); monkeypatch.setattr(gh_doodles, "USED", used)
    def fake_require(s):
        if s["id"] == "long": raise ValueError("Short dialogue needs 60-85 spoken words")
    monkeypatch.setattr(dialogue_quality, "require_story", fake_require)
    assert [s["id"] for s in gh_doodles.unused()] == ["ok"]


def test_talk_mode_skips_old_podcast_stories(tmp_path, monkeypatch):
    """2026-12-12: with the talk engine only the new action stories (they name a place) are made."""
    import dialogue_quality
    old = {"id": "pod", "style": "v2", "dialogue_policy": dialogue_quality.POLICY}
    new = {"id": "act", "style": "v2", "dialogue_policy": dialogue_quality.POLICY, "place": "a sunny park"}
    pool = tmp_path / "pool.json"; pool.write_text(json.dumps([old, new]))
    used = tmp_path / "used.json"; used.write_text("[]")
    monkeypatch.setattr(gh_doodles, "POOL", pool); monkeypatch.setattr(gh_doodles, "USED", used)
    monkeypatch.setattr(dialogue_quality, "require_story", lambda s: None)
    monkeypatch.setenv("DOODLES_ACTION_STORIES", "1")
    assert [s["id"] for s in gh_doodles.unused()] == ["act"]
    monkeypatch.setenv("DOODLES_ACTION_STORIES", "0")
    assert [s["id"] for s in gh_doodles.unused()] == ["pod", "act"]
