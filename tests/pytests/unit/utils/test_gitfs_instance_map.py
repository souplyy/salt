"""
Tests for GitFS instance reuse.
"""

import copy

import tornado.ioloop

import salt.config
import salt.utils.gitfs


def _clear_instances():
    salt.utils.gitfs.GitFS.instance_map.pop(tornado.ioloop.IOLoop.current(), None)


def test_instances_are_scoped_to_cache_root(tmp_path):
    """
    A GitFS instance created for one cachedir must not be reused for another.
    Regression test for #71180.
    """
    _clear_instances()
    try:

        def make_opts(dirname):
            opts = copy.deepcopy(salt.config.DEFAULT_MASTER_OPTS)
            opts["cachedir"] = str(tmp_path / dirname)
            opts["verified_gitfs_provider"] = "mocked"
            return opts

        first_opts = make_opts("first")
        second_opts = make_opts("second")
        providers = {"mocked": object}

        first = salt.utils.gitfs.GitFS(first_opts, [], git_providers=providers)
        assert salt.utils.gitfs.GitFS(first_opts, [], git_providers=providers) is first

        second = salt.utils.gitfs.GitFS(second_opts, [], git_providers=providers)
        assert second is not first
        assert second.cache_root != first.cache_root
        assert (
            salt.utils.gitfs.GitFS(second_opts, [], git_providers=providers) is second
        )
    finally:
        _clear_instances()
