import pytest

import salt.modules.win_firewall as win_firewall
from tests.support.mock import MagicMock, patch


@pytest.fixture
def configure_loader_modules():
    return {win_firewall: {"__salt__": {}}}


def test_add_rule_allows_omitted_localport():
    run_all = MagicMock(return_value={"retcode": 0, "stdout": "Ok."})

    with patch.dict(win_firewall.__salt__, {"cmd.run_all": run_all}):
        assert win_firewall.add_rule("myservice", protocol="any") is True

    cmd = run_all.call_args.args[0]
    assert "protocol=any" in cmd
    assert not any(arg.startswith("localport=") for arg in cmd)


def test_add_rule_includes_specified_localport():
    run_all = MagicMock(return_value={"retcode": 0, "stdout": "Ok."})

    with patch.dict(win_firewall.__salt__, {"cmd.run_all": run_all}):
        assert win_firewall.add_rule("myservice", localport=445, protocol="tcp") is True

    assert "localport=445" in run_all.call_args.args[0]
