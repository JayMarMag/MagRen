
import magren.renamer as renamer


def use_labels(monkeypatch, labels):
    monkeypatch.setattr(
        renamer,
        "get_magika_label",
        lambda path: labels.get(path.name, "unknown"),
    )


def test_dry_run_reports_without_changes(tmp_path, monkeypatch):
    source = tmp_path / "photo.txt"
    source.write_text("image")
    use_labels(monkeypatch, {"photo.txt": "jpeg"})

    results = renamer.rename_files(tmp_path, dry_run=True, mapping={"jpeg": ".jpg"})

    assert results[0]["status"] == "would_rename"
    assert source.exists()


def test_skip_conflict(tmp_path, monkeypatch):
    source = tmp_path / "photo.txt"
    source.write_text("image")
    (tmp_path / "photo.jpg").write_text("existing")
    use_labels(monkeypatch, {"photo.txt": "jpeg"})

    results = renamer.rename_files(
        tmp_path,
        mapping={"jpeg": ".jpg"},
        strategy="skip",
    )

    source_result = next(r for r in results if r["original"] == "photo.txt")
    assert source_result["status"] == "skipped_conflict"
    assert source.exists()


def test_suffix_conflict_and_backup(tmp_path, monkeypatch):
    source = tmp_path / "photo.txt"
    source.write_text("image")
    (tmp_path / "photo.jpg").write_text("existing")
    use_labels(monkeypatch, {"photo.txt": "jpeg"})

    results = renamer.rename_files(
        tmp_path,
        mapping={"jpeg": ".jpg"},
        strategy="suffix",
        backup=True,
    )

    source_result = next(r for r in results if r["original"] == "photo.txt")
    assert source_result["status"] == "renamed"
    assert (tmp_path / "photo-1.jpg").exists()
    assert (tmp_path / "photo.txt.bak").exists()
    assert (tmp_path / renamer.MANIFEST_NAME).exists()


def test_overwrite_uses_backup_and_undo(tmp_path, monkeypatch):
    source = tmp_path / "photo.txt"
    source.write_text("image")
    target = tmp_path / "photo.jpg"
    target.write_text("existing")
    use_labels(monkeypatch, {"photo.txt": "jpeg"})

    results = renamer.rename_files(
        tmp_path,
        mapping={"jpeg": ".jpg"},
        strategy="overwrite",
        backup=True,
    )

    source_result = next(r for r in results if r["original"] == "photo.txt")
    assert source_result["status"] == "renamed"
    assert target.read_text() == "image"
    assert (tmp_path / "photo.jpg.bak").exists()

    undo = renamer.undo_renames(tmp_path)

    assert undo[0]["status"] == "restored"
    assert source.read_text() == "image"
    assert not (tmp_path / renamer.MANIFEST_NAME).exists()


def test_recursive_and_exclude(tmp_path, monkeypatch):
    nested = tmp_path / "nested"
    nested.mkdir()
    included = nested / "a.txt"
    excluded = nested / "skip.tmp"
    included.write_text("a")
    excluded.write_text("b")
    use_labels(monkeypatch, {"a.txt": "txt", "skip.tmp": "txt"})

    results = renamer.rename_files(
        tmp_path,
        recursive=True,
        exclude=["*.tmp"],
        mapping={"txt": ".txt"},
    )

    assert [r["original"] for r in results] == ["a.txt"]
    assert excluded.exists()
