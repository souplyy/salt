import pytest

from salt.exceptions import SaltInvocationError
from salt.runners import manage
from tests.support.mock import MagicMock, patch


@pytest.fixture
def configure_loader_modules():
    return {
        manage: {"__opts__": {"conf_file": "", "timeout": 5, "gather_job_timeout": 10}}
    }


def test_deprecation_58638():
    # check that type error will be raised
    pytest.raises(TypeError, manage.list_state, show_ipv4="data")

    # check that show_ipv4 will raise an error
    # Python 3.13+ appends a ``. Did you mean 'show_ip'?`` suggestion to
    # the TypeError when an unexpected kwarg matches a similar parameter.
    # The pattern only anchors the start, so it accepts both the older bare
    # message and the newer one with the trailing suggestion.
    with pytest.raises(
        TypeError,
        match=r"^list_state\(\) got an unexpected keyword argument 'show_ipv4'",
    ):
        manage.list_state(show_ipv4="data")  # pylint: disable=unexpected-keyword-arg


def test_status_reports_unresponsive_minion_as_down():
    """
    manage.status/up/down must classify a key-accepted but unresponsive minion
    as down, not up.

    Regression (3007.0): _ping gathers test.ping returns via
    LocalClient.get_cli_event_returns and counts every yielded minion id as a
    return. When get_cli_event_returns is called with expect_minions=True (its
    default since 3007.0), the gather yields a
    ``{"out": "no_return", "ret": "Minion did not return..."}`` placeholder for
    every non-responder, so _ping counted non-responders as up and "down" was
    always empty. _ping must request only real returns (expect_minions=False).
    """
    mock_client = MagicMock()
    mock_client.run_job.return_value = {
        "jid": "20260101000000000000",
        "minions": ["alive-minion", "dead-minion"],
    }
    mock_client._get_timeout.return_value = 5
    # With expect_minions=False, only the responder yields a return; the
    # non-responder produces no entry (no timeout placeholder).
    mock_client.get_cli_event_returns.return_value = iter(
        [{"alive-minion": {"ret": True}}]
    )

    with patch("salt.client.get_local_client") as get_local_client:
        get_local_client.return_value.__enter__.return_value = mock_client
        result = manage.status(tgt="*")

    assert result == {"up": ["alive-minion"], "down": ["dead-minion"]}
    # The fix: _ping must opt out of the per-target timeout placeholders.
    _, kwargs = mock_client.get_cli_event_returns.call_args
    assert kwargs.get("expect_minions") is False


@pytest.mark.parametrize("removekeys", ["minion-a", "web*", 1, ["minion-a"]])
def test_down_rejects_non_boolean_removekeys(removekeys):
    """
    ``salt-run manage.down <minion_id>`` binds the minion id to ``removekeys``
    (the first positional argument). It must not be taken as "delete keys"
    for every down minion.
    """
    with patch.object(
        manage, "status", MagicMock(return_value={"down": ["minion-a", "minion-b"]})
    ) as status, patch("salt.wheel.Wheel") as wheel:
        with pytest.raises(
            SaltInvocationError, match="removekeys must be True or False"
        ):
            manage.down(removekeys)
    status.assert_not_called()
    wheel.assert_not_called()


@pytest.mark.parametrize(
    "removekeys,deleted",
    [
        (True, ["minion-a", "minion-b"]),
        ("True", ["minion-a", "minion-b"]),
        ("true", ["minion-a", "minion-b"]),
        (False, []),
        ("False", []),
    ],
)
def test_down_removekeys_boolean(removekeys, deleted):
    with patch.object(
        manage, "status", MagicMock(return_value={"down": ["minion-a", "minion-b"]})
    ), patch("salt.wheel.Wheel") as wheel:
        assert manage.down(removekeys=removekeys) == ["minion-a", "minion-b"]
    calls = [
        call.kwargs["match"] for call in wheel.return_value.call_func.call_args_list
    ]
    assert calls == deleted


def test_down_default_does_not_delete_keys():
    with patch.object(
        manage, "status", MagicMock(return_value={"down": ["minion-a"]})
    ) as status, patch("salt.wheel.Wheel") as wheel:
        assert manage.down(tgt="minion-a") == ["minion-a"]
    assert status.call_args.kwargs["tgt"] == "minion-a"
    wheel.assert_not_called()


def test_safe_accept_validates_current_fingerprints():
    """
    safe_accept must unwrap salt-ssh returns, compare SHA256 fingerprints, and
    use the minion ID rather than the roster alias. Regression test for #54887.
    """
    fingerprint = ":".join(["ab"] * 32)
    ssh_result = {
        "roster-alias": {
            "return": fingerprint,
            "id": "minion1",
            "retcode": 0,
        }
    }
    opts = {"hash_type": "sha256", "conf_file": "/etc/salt/master"}
    ssh_client = MagicMock()
    ssh_client.cmd.return_value = ssh_result
    key = MagicMock()
    key.__enter__.return_value = key
    key.finger.return_value = {
        "minions": {},
        "minions_pre": {"minion1": fingerprint},
    }
    jid_event = MagicMock()

    with patch.object(manage, "__opts__", opts, create=True), patch.object(
        manage, "__jid_event__", jid_event, create=True
    ), patch(
        "salt.runners.manage.salt.client.ssh.client.SSHClient",
        return_value=ssh_client,
    ) as ssh_class, patch(
        "salt.runners.manage.salt.key.Key", return_value=key
    ), patch(
        "salt.runners.manage.subprocess.call", return_value=0
    ) as subprocess_call:
        accepted, failures = manage.safe_accept("roster-alias")

    assert failures == {}
    assert accepted == ssh_result
    ssh_class.assert_called_once_with(mopts=opts)
    ssh_client.cmd.assert_called_once_with(
        "roster-alias", "key.finger", arg=["sha256"], tgt_type="glob"
    )
    key.finger.assert_called_once_with("minion1")
    subprocess_call.assert_called_once_with(["salt-key", "-qya", "minion1"])


def test_safe_accept_handles_multiple_results_without_mutating_returns():
    """
    Existing and rejected keys must not mutate the salt-ssh return dictionary
    while it is being iterated. Regression test for #54887.
    """
    fingerprint = ":".join(["ab"] * 32)
    other_fingerprint = ":".join(["cd"] * 32)
    ssh_result = {
        "already": {"return": fingerprint, "id": "accepted-minion"},
        "mismatch": {"return": fingerprint, "id": "mismatched-minion"},
    }
    ssh_client = MagicMock()
    ssh_client.cmd.return_value = ssh_result
    key = MagicMock()
    key.__enter__.return_value = key
    key.finger.side_effect = lambda minion: {
        "minions": {"accepted-minion": fingerprint},
        "minions_pre": {"mismatched-minion": other_fingerprint},
    }

    with patch.object(
        manage, "__opts__", {"hash_type": "sha256"}, create=True
    ), patch.object(manage, "__jid_event__", MagicMock(), create=True), patch(
        "salt.runners.manage.salt.client.ssh.client.SSHClient",
        return_value=ssh_client,
    ), patch(
        "salt.runners.manage.salt.key.Key", return_value=key
    ), patch(
        "salt.runners.manage.subprocess.call", return_value=0
    ) as subprocess_call:
        accepted, failures = manage.safe_accept("target")

    assert accepted == {}
    assert list(failures) == ["mismatched-minion"]
    assert "does not match" in failures["mismatched-minion"]
    subprocess_call.assert_not_called()
