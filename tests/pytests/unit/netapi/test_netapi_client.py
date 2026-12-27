import pytest

import salt.netapi
from tests.support.mock import patch


@pytest.mark.parametrize(
    "transport,expected",
    (
        ("zeromq", False),
        ("tcp", True),
        ("ws", True),
    ),
)
def test_is_master_running_ws_uses_publish_pull_ipc(tmp_path, transport, expected):
    """
    TCP and websocket masters both use publish_pull.ipc for their publish
    channel, so salt-api must treat them the same. Regression test for #71023.
    """
    (tmp_path / "publish_pull.ipc").touch()
    client = object.__new__(salt.netapi.NetapiClient)
    client.opts = {"transport": transport, "sock_dir": str(tmp_path)}

    with patch("salt.utils.platform.is_windows", return_value=False):
        assert client._is_master_running() is expected
