import json

from crypto_post_lint.cli import main

CLEAN = "Checked three Solana tokens today. Two had an open mint authority."


def test_clean_text_exit_zero(capsys):
    assert main(["--text", CLEAN]) == 0
    out = capsys.readouterr().out
    assert "Score: 50/50  OK" in out
    assert "not financial advice" in out


def test_bad_text_exit_one(capsys):
    assert main(["--text", "Guaranteed 100x, buy now"]) == 1
    assert "shill" in capsys.readouterr().out


def test_json_output(capsys):
    main(["--json", "--text", CLEAN])
    data = json.loads(capsys.readouterr().out)
    assert data["score"] == 50 and data["verdict"] == "OK"


def test_file_input(tmp_path, capsys):
    f = tmp_path / "draft.txt"
    f.write_text(CLEAN, encoding="utf-8")
    assert main([str(f)]) == 0


def test_empty_is_usage_error(capsys):
    assert main(["--text", "   "]) == 2


def test_save_adds_to_history_then_repeat_is_caught(tmp_path, capsys):
    h = tmp_path / "history.jsonl"
    assert main(["--text", CLEAN, "--history", str(h), "--save"]) == 0
    assert len(h.read_text().splitlines()) == 1
    assert main(["--text", CLEAN, "--history", str(h), "--save"]) == 1
    # a repeat is FIX, so it is not saved twice
    assert len(h.read_text().splitlines()) == 1


def test_save_without_history_is_error(capsys):
    assert main(["--text", CLEAN, "--save"]) == 2


def test_banned_file(tmp_path, capsys):
    b = tmp_path / "banned.txt"
    b.write_text("mint authority\n", encoding="utf-8")
    assert main(["--text", CLEAN, "--banned", str(b)]) == 1
    assert "banned" in capsys.readouterr().out


def test_default_banned_file_is_picked_up_from_cwd(tmp_path, monkeypatch, capsys):
    (tmp_path / "banned_terms.local.txt").write_text("solana\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main(["--text", CLEAN]) == 1


def test_gitignore_keeps_banned_files_out():
    from pathlib import Path

    text = (Path(__file__).resolve().parent.parent / ".gitignore").read_text()
    assert "banned_terms.local.txt" in text and "history.jsonl" in text


def test_custom_limit(capsys):
    assert main(["--text", "x" * 50, "--limit", "40"]) == 1
