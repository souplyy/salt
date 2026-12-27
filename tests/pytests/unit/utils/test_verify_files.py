import salt.utils.verify as verify
from tests.support.mock import patch


def test_verify_files_creates_missing_log_file_on_windows(tmp_path):
    log_file = tmp_path / "missing" / "minion.log"

    with patch("salt.utils.platform.is_windows", return_value=True):
        assert verify.verify_files([str(log_file)], "root") is True

    assert log_file.is_file()
