"""The safety net itself: if these fail, the other tests prove less than they seem to."""

import socket
import urllib.request

import paths
import pytest
from conftest import ROOT


def test_a_real_connection_fails_the_test():
    with pytest.raises(pytest.fail.Exception, match="network"):
        urllib.request.urlopen("http://example.com", timeout=1)
    with pytest.raises(pytest.fail.Exception, match="network"):
        socket.create_connection(("127.0.0.1", 9))


def test_a_swallowed_connection_still_fails_the_test(watch):
    with pytest.raises(pytest.fail.Exception, match="network"):
        watch.read({"name": "Acme", "ats": "greenhouse", "slug": "acme"})


def test_the_sandbox_never_points_at_the_real_profile(sandbox):
    for folder in (paths.ME, paths.OUT, paths.seen_log(), *paths.DATA_DIRS[:2]):
        assert ROOT / "me" not in (folder, *folder.parents)
        assert ROOT / "out" not in (folder, *folder.parents)
