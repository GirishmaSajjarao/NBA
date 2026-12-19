import sys
import pytest
from test_restart import server

def test_edge(tmp_path):
    pytest.importorskip("playwright")
    if sys.platform!="win32":pytest.skip("Windows Edge required")
    from web_test import journey
    with server(tmp_path) as url:
        journey(url,False)
