"""
Tests for highstate document generation.
"""

import salt.modules.highstate_doc as highstate_doc


def test_processor_markdown_returns_unicode_strings():
    """
    Markdown fragments are already unicode strings on Python 3 and must not be
    decoded. Regression test for #56058.
    """
    lowstate_item = {
        "state": "test",
        "fun": "nop",
        "name": "example",
        "__id__": "example",
        "require": [{"cmd": "dependency"}],
    }

    ret = highstate_doc.processor_markdown(lowstate_item, {})

    assert ret["markdown"]["requisites"] == (
        "require:\n * [cmd: dependency](#cmd-dependency)\n"
    )
    assert isinstance(ret["markdown"]["requisites"], str)
    assert isinstance(ret["markdown"]["details"], str)
