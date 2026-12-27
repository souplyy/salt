"""
Regression tests for not caching grains after grain loading errors (#53536).
"""

import os

import salt.loader
from tests.support.mock import patch


def _grain(retval, module):
    def _func(**kwargs):
        return retval

    _func.__module__ = module
    return _func


def _failing_grain(module):
    def _func(**kwargs):
        raise RuntimeError("grain broke")

    _func.__module__ = module
    return _func


class _StubGrainLoader:
    loaded_base_name = "salt.loaded"

    def __init__(self, funcs, order):
        self._funcs = funcs
        self._order = order

    def __iter__(self):
        return iter(self._order)

    def __getitem__(self, key):
        return self._funcs[key]

    def clear(self):
        pass

    def clean_modules(self):
        pass


def _run_grains(stub, tmp_path):
    opts = {"cachedir": str(tmp_path), "grains_cache": True}
    with patch("salt.loader.grain_funcs", return_value=stub):
        return salt.loader.grains(opts)


def test_grains_cache_not_written_after_grain_error(tmp_path):
    failing = _failing_grain("salt.loaded.ext.grains.broken")
    working = _grain({"working": True}, "salt.loaded.ext.grains.working")
    stub = _StubGrainLoader(
        {"broken.grain": failing, "working.grain": working},
        order=["broken.grain", "working.grain"],
    )

    result = _run_grains(stub, tmp_path)

    assert result["working"] is True
    assert not os.path.exists(tmp_path / "grains.cache.p")


def test_grains_error_removes_existing_cache(tmp_path):
    cache_file = tmp_path / "grains.cache.p"
    cache_file.write_bytes(b"stale-cache")
    failing = _failing_grain("salt.loaded.ext.grains.broken")
    stub = _StubGrainLoader({"broken.grain": failing}, order=["broken.grain"])

    _run_grains(stub, tmp_path)

    assert not cache_file.exists()


def test_grains_cache_written_without_grain_errors(tmp_path):
    working = _grain({"working": True}, "salt.loaded.ext.grains.working")
    stub = _StubGrainLoader({"working.grain": working}, order=["working.grain"])

    result = _run_grains(stub, tmp_path)

    assert result["working"] is True
    assert os.path.exists(tmp_path / "grains.cache.p")
