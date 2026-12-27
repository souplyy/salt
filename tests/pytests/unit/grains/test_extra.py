"""
tests.pytests.unit.grains.test_extra
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
"""

import pytest

import salt.grains.extra as extra
import salt.utils.platform
from tests.support.mock import MagicMock, patch


@pytest.fixture
def configure_loader_modules():
    return {extra: {}}


def test_static_grains_file_conflicting_keys(tmp_path):
    """
    Test that static grains files with conflicting keys don't result in failure
    to load all grains from that file.
    """
    with (tmp_path / "grains").open("w") as fh:
        fh.write('foo: bar\nfoo: baz\nno_conflict_here: "yay"\n')

    with patch.object(
        salt.utils.platform, "is_proxy", MagicMock(return_value=False)
    ), patch("salt.grains.extra.__opts__", {"conf_file": str(tmp_path / "minion")}):
        static_grains = extra.config()
        assert "no_conflict_here" in static_grains


@pytest.mark.parametrize(
    "shell", ["", "/bin/false", "/sbin/nologin", "/usr/sbin/nologin"]
)
def test_shell_grain_ignores_non_shells(shell):
    """
    A service account's nologin shell is not a usable command interpreter and
    must not become the default shell grain. Regression test for #70440.
    """
    with patch.dict("os.environ", {"SHELL": shell}, clear=True), patch(
        "salt.utils.platform.is_windows", MagicMock(return_value=False)
    ):
        assert extra.shell() == {"shell": "/bin/sh"}


def test_shell_grain_preserves_usable_shell():
    with patch.dict("os.environ", {"SHELL": "/bin/zsh"}, clear=True), patch(
        "salt.utils.platform.is_windows", MagicMock(return_value=False)
    ):
        assert extra.shell() == {"shell": "/bin/zsh"}
