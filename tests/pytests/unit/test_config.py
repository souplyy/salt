"""
tests.pytests.unit.test_config
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Unit tests for salt's config modulet
"""

import pathlib

import pytest

import salt.config
import salt.syspaths
import salt.utils.files
from salt.exceptions import SaltConfigurationError


def test_call_id_function(tmp_path):
    "Defining id_function works as expected"
    cache_dir = tmp_path / "cache"
    extmods = tmp_path / "extmods"
    opts = {
        "id_function": {"grains.get": {"key": "osfinger"}},
        "cachedir": str(cache_dir),
        "extension_modules": str(extmods),
        "grains": {"osfinger": "meh"},
    }
    ret = salt.config.call_id_function(opts)
    assert ret == "meh"


def test_prepend_root_dir(tmp_path):
    root = tmp_path / "root"
    opts = {
        "root_dir": root,
        "foo": str(pathlib.Path(salt.syspaths.ROOT_DIR) / "var" / "foo"),
    }
    salt.config.prepend_root_dir(opts, ["foo"])
    assert opts["foo"] == str(root / "var" / "foo")


@pytest.mark.parametrize("grains_value", ["", '""', "[]", "foo", "42", "[1, 2]"])
def test_minion_config_non_dict_grains_reverts_to_default(grains_value, tmp_path):
    """
    The 'grains' minion config option must be a mapping. Any non-dict
    value (an empty scalar, a string, a number, a list, ...) should be
    silently defaulted to an empty dict instead of being left as-is,
    which previously caused a crash in the loader when it tried to
    build the NamespacedDictWrapper for __grains__. See issue #61321.
    """
    conf_file = str(tmp_path / "minion")
    with salt.utils.files.fopen(conf_file, "w") as wfh:
        wfh.write(f"root_dir: /\nkey_logfile: key\ngrains: {grains_value}\n")
    config = salt.config.minion_config(conf_file)
    assert config["grains"] == {}


# ---------------------------------------------------------------------------
# Tests for discovery requiring master_finger on minions (CVE-2026-47815)
# ---------------------------------------------------------------------------


def test_discovery_requires_master_finger_for_minion():
    opts = {"__role": "minion", "discovery": True}
    with pytest.raises(SaltConfigurationError, match="master_finger"):
        salt.config._update_discovery_config(opts)


def test_discovery_with_master_finger_succeeds():
    opts = {"__role": "minion", "discovery": True, "master_finger": "AA:BB:CC:DD"}
    salt.config._update_discovery_config(opts)
    assert opts["discovery"]["attempts"] == 3


def test_discovery_with_insecure_auth_opt_succeeds():
    opts = {
        "__role": "minion",
        "discovery": True,
        "discovery_insecure_auth": True,
    }
    salt.config._update_discovery_config(opts)
    assert opts["discovery"]["attempts"] == 3


def test_discovery_master_role_does_not_require_master_finger():
    opts = {"__role": "master", "discovery": True}
    salt.config._update_discovery_config(opts)
    discovery = opts["discovery"]
    assert isinstance(discovery, dict)
    assert "attempts" not in discovery  # pylint: disable=unsupported-membership-test


def test_event_publish_timeout_default_registered_in_master_opts():
    # The publish timeout is a master-side event-bus option (#69824).
    assert salt.config.DEFAULT_MASTER_OPTS["event_publish_timeout"] == 60


def test_event_publish_timeout_not_registered_in_minion_opts():
    assert "event_publish_timeout" not in salt.config.DEFAULT_MINION_OPTS


def test_syndic_retries_from_master_config_not_shadowed_by_minion_default(tmp_path):
    """
    The documented master-side syndic_retries value must not be replaced by
    the implicit minion default when the configurations are merged.
    Regression test for #71196.
    """
    master_conf = tmp_path / "master"
    minion_conf = tmp_path / "minion"
    master_conf.write_text(
        f"root_dir: {tmp_path}\nsyndic_master: 127.0.0.1\nsyndic_retries: 20\n"
    )
    minion_conf.write_text(f"root_dir: {tmp_path}\nid: syndic\n")

    opts = salt.config.syndic_config(str(master_conf), str(minion_conf))

    assert opts["syndic_retries"] == 20


def test_syndic_retries_minion_config_still_overrides_master_default(tmp_path):
    """
    An explicit minion-side syndic_retries value retains its historical
    precedence over the master-side default.
    """
    master_conf = tmp_path / "master"
    minion_conf = tmp_path / "minion"
    master_conf.write_text(f"root_dir: {tmp_path}\nsyndic_master: 127.0.0.1\n")
    minion_conf.write_text(f"root_dir: {tmp_path}\nid: syndic\nsyndic_retries: 20\n")

    opts = salt.config.syndic_config(str(master_conf), str(minion_conf))

    assert opts["syndic_retries"] == 20
