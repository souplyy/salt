import pytest

import salt.modules.quota as quota
from tests.support.mock import MagicMock, patch


@pytest.fixture
def configure_loader_modules():
    return {quota: {"__salt__": {}}}


def test_get_mode_ignores_quotaon_status():
    stdout = """\
group quota on /mnt/data (/dev/sda1) is on
user quota on /mnt/data (/dev/sda1) is on
project quota on /mnt/data (/dev/sda1) is off
"""
    mock_run = MagicMock(return_value=stdout)

    with patch.dict(quota.__salt__, {"cmd.run": mock_run}):
        assert quota.get_mode("/dev/sda1") == {
            "/mnt/data": {
                "device": "/dev/sda1",
                "group": "on",
                "project": "off",
                "user": "on",
            }
        }

    mock_run.assert_called_once_with(
        "quotaon -p /dev/sda1", python_shell=False, ignore_retcode=True
    )
