import re

import salt.client.ssh
import salt.fileclient
from tests.support.mock import MagicMock, patch


def test_internal_modules_are_not_synced_as_extmods(master_opts):
    fsclient = salt.fileclient.FSClient(master_opts)
    tar = MagicMock()
    with patch("tarfile.open", return_value=tar):
        salt.client.ssh.mod_data(fsclient)
    ptrn = re.compile(
        r".*/salt/(modules|states|grains|renderers|returners|utils)/\w+\.py$"
    )
    for call in tar.add.call_args_list:
        assert not ptrn.match(call[0][0])


def test_all_dynamic_module_types_are_synced_from_file_roots(master_opts, tmp_path):
    """
    salt-ssh extension module archives should include every dynamic module
    type supported by saltutil.sync_all. Regression test for #71063.
    """
    sync_refs = (
        "beacons",
        "clouds",
        "engines",
        "executors",
        "grains",
        "log_handlers",
        "matchers",
        "modules",
        "output",
        "pillar",
        "proxy",
        "renderers",
        "resources",
        "returners",
        "sdb",
        "serializers",
        "states",
        "thorium",
        "tops",
        "utils",
        "wrapper",
    )
    root = tmp_path / "file-root"
    for ref in sync_refs:
        mod_dir = root / f"_{ref}"
        mod_dir.mkdir(parents=True)
        (mod_dir / "custom_ext.py").write_text("# custom extension\n")

    opts = master_opts.copy()
    opts["file_roots"] = {"base": [str(root)]}
    opts["cachedir"] = str(tmp_path / "cache")
    fsclient = salt.fileclient.FSClient(opts)
    tar = MagicMock()
    with patch("tarfile.open", return_value=tar):
        salt.client.ssh.mod_data(fsclient)

    archive_names = [call.args[1] for call in tar.add.call_args_list]
    for ref in sync_refs:
        assert f"{ref}/custom_ext.py" in archive_names
