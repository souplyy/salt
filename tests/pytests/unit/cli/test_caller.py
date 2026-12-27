"""
Tests for salt-call caller behavior.
"""

from types import SimpleNamespace

import salt.cli.caller
import salt.payload
from tests.support.mock import patch


def test_salt_call_proc_file_includes_parsed_args(tmp_path):
    """
    The salt-call proc file must include arguments so saltutil.running reports
    the same job metadata as master-initiated jobs. Regression test for #65449.
    """
    serialized = []

    def echo(*args, **kwargs):
        return {"args": args, "kwargs": kwargs}

    def execute(opts, data, func, args, kwargs):
        return func(*args, **kwargs)

    opts = {
        "fun": "test.echo",
        "arg": ["mystate", "pillarenv=dev"],
        "no_parse": [],
        "cachedir": str(tmp_path),
        "local": True,
        "file_client": "local",
        "master_type": "disable",
        "cache_jobs": False,
        "return": "",
        "metadata": None,
        "id": "minion",
    }
    caller = salt.cli.caller.BaseCaller.__new__(salt.cli.caller.BaseCaller)
    caller.opts = opts
    caller.minion = SimpleNamespace(
        functions={"test.echo": echo},
        executors={"direct_call.execute": execute},
        function_errors={},
        returners={},
    )

    def dump(data):
        serialized.append(data)
        return b""

    with patch("salt.cli.caller.salt.payload.dumps", side_effect=dump):
        with patch(
            "salt.cli.caller.salt.minion.get_proc_dir", return_value=str(tmp_path)
        ):
            ret = caller.call()

    assert "__pub_arg" not in ret["return"]["kwargs"]
    assert serialized
    assert serialized[0]["arg"] == [
        "mystate",
        {"pillarenv": "dev", "__kwarg__": True},
    ]
