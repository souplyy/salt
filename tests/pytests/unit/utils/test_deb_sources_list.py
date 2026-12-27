import builtins

import salt.utils.pkg.deb as deb
from tests.support.mock import patch


def _sources_list(entries):
    sources = deb.SourcesList.__new__(deb.SourcesList)
    sources.list = entries
    return sources


def test_save_does_not_rewrite_unchanged_source_files(tmp_path):
    unchanged = tmp_path / "unchanged.list"
    changed = tmp_path / "changed.list"
    line = "deb http://example.com/debian bookworm main\n"
    unchanged.write_text(line)
    changed.write_text("deb http://example.com/debian bookworm old\n")
    entries = [
        deb.SourceEntry(line, str(unchanged)),
        deb.SourceEntry(line, str(changed)),
    ]
    sources = _sources_list(entries)

    real_open = builtins.open
    write_handles = []

    def fopen(path, mode="r", *args, **kwargs):
        handle = real_open(path, mode, *args, **kwargs)
        if "w" in mode:
            write_handles.append(handle)
        return handle

    with patch("salt.utils.files.fopen", side_effect=fopen):
        sources.save()

    assert len(write_handles) == 1
    assert write_handles[0].name == str(changed)
    assert unchanged.read_text() == line
    assert changed.read_text() == line
