"""
Import-time tests for salt.utils.win_pwsh.
"""

import builtins
import importlib

import salt.utils.win_pwsh as win_pwsh


def test_clr_runtime_error_does_not_break_module_import(monkeypatch):
    """
    pythonnet raises RuntimeError rather than ImportError when the installed
    .NET runtime is too old. That must not make importing win_pwsh fail.
    Regression test for #70964.
    """
    real_import = builtins.__import__

    def import_without_usable_clr(name, *args, **kwargs):
        if name == "clr":
            raise RuntimeError("incompatible .NET runtime")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_without_usable_clr)
    try:
        importlib.reload(win_pwsh)
        assert win_pwsh.HAS_CLR is False
        assert callable(win_pwsh.run_dict)
    finally:
        monkeypatch.undo()
        importlib.reload(win_pwsh)
