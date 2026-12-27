import salt.modules.win_pkg as win_pkg


def test_hidden_parent_of_winrepo_cache_is_not_skipped(tmp_path):
    local_dest = tmp_path / ".cache" / "files" / "base" / "win" / "repo-ng"
    package_dir = local_dest / "package"

    assert not win_pkg._in_hidden_repo_dir(str(local_dest), str(local_dest))
    assert not win_pkg._in_hidden_repo_dir(str(package_dir), str(local_dest))


def test_hidden_directories_inside_winrepo_cache_are_skipped(tmp_path):
    local_dest = tmp_path / "repo-ng"

    assert win_pkg._in_hidden_repo_dir(str(local_dest / ".git"), str(local_dest))
    assert win_pkg._in_hidden_repo_dir(
        str(local_dest / "package" / ".hidden"), str(local_dest)
    )
