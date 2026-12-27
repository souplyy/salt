"""
Unit tests for pure helpers in the win_task execution module.
"""

import pytest

import salt.modules.win_task as win_task


@pytest.mark.parametrize(
    "user_name,password,expected_type,expected_password",
    [
        ("DOMAIN\\msa-test$", None, win_task.TASK_LOGON_PASSWORD, None),
        ("DOMAIN\\msa-test$", "ignored", win_task.TASK_LOGON_PASSWORD, None),
        ("DOMAIN\\user", "secret", win_task.TASK_LOGON_PASSWORD, "secret"),
        ("DOMAIN\\user", None, win_task.TASK_LOGON_INTERACTIVE_TOKEN, None),
    ],
)
def test_get_user_logon_type(user_name, password, expected_type, expected_password):
    """
    Managed service accounts use the password logon type without a password.
    Regression test for #70458.
    """
    assert win_task._get_user_logon_type(user_name, password) == (
        expected_type,
        expected_password,
    )
