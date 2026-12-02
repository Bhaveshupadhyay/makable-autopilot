"""The bank of scripts: claiming the next, marking it made, giving it back, and the tally."""

import importlib.machinery
import importlib.util
import json
from pathlib import Path

import pytest

loader = importlib.machinery.SourceFileLoader("bank", str(Path(__file__).parents[1] / "bin" / "bank"))
spec = importlib.util.spec_from_loader("bank", loader)
bank = importlib.util.module_from_spec(spec)
loader.exec_module(bank)


@pytest.fixture
def channel(tmp_path: Path) -> Path:
    scripts = [
        {"id": n, "slug": f"story-{n}", "file": f"scripts/{n:03}-story-{n}.md", "tags": {"hook": f"H{n % 2 + 1}"},
         "status": "unused", "attempts": 0, "run": None, "youtube": None, "notes": []}
        for n in (1, 2, 3)
    ]
    scripts[0]["status"] = "used"
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "index.json").write_text(json.dumps({"scripts": scripts}))
    return tmp_path


def test_next_is_the_lowest_unused_one(channel: Path) -> None:
    assert bank.claim(channel)["id"] == 2
    assert bank.load(channel)["scripts"][1]["status"] == "in-progress"


def test_a_script_left_in_progress_is_taken_again_first(channel: Path) -> None:
    bank.claim(channel)
    assert bank.claim(channel)["id"] == 2  # the run that claimed it died


def test_a_script_given_back_twice_is_skipped(channel: Path) -> None:
    bank.claim(channel)
    assert bank.release(channel, 2, "QA failed")["status"] == "unused"
    assert bank.claim(channel)["id"] == 2
    script = bank.release(channel, 2, "QA failed again")
    assert script["status"] == "skipped" and len(script["notes"]) == 2
    assert bank.claim(channel)["id"] == 3


def test_done_keeps_the_run_and_the_video(channel: Path) -> None:
    bank.claim(channel)
    script = bank.done(channel, 2, "2026-12-01-story-2", "vid12345678")
    assert script["status"] == "used" and script["youtube"] == "vid12345678"
    assert bank.status(channel).startswith("1 unused, 0 in-progress, 2 used")


def test_the_tally_takes_each_runs_numbers(channel: Path) -> None:
    index = bank.load(channel)
    for script, views in zip(index["scripts"][:2], (1000, 3000), strict=True):
        script.update(status="used", run=f"run-{script['id']}")
        insights = channel / "runs" / f"run-{script['id']}" / "insights"
        insights.mkdir(parents=True)
        (insights / "youtube.json").write_text(json.dumps({"summary": {"views": views, "watched_share": 0.5}}))
    bank.save(channel, index)
    table = bank.tally(channel)
    assert "| hook | H1 | 1 | 3000 |" in table and "| hook | H2 | 1 | 1000 |" in table


def test_abandon_gives_back_what_a_dead_run_claimed(channel: Path) -> None:
    bank.claim(channel)
    (script,) = bank.abandon(channel, "the run failed before its verdict")
    assert script["id"] == 2 and script["status"] == "unused" and script["attempts"] == 1
    assert bank.abandon(channel, "again") == []


def test_next_with_an_id_takes_that_script_out_of_turn(channel: Path) -> None:
    assert bank.claim(channel, 3)["id"] == 3
    assert bank.claim(channel)["id"] == 3  # left in progress, so taken again first


def test_next_with_the_id_of_a_used_script_stops(channel: Path) -> None:
    with pytest.raises(SystemExit):
        bank.claim(channel, 1)
