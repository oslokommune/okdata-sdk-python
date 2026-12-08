import socket

import pytest
from requests.adapters import HTTPAdapter
from requests.exceptions import ReadTimeout
from requests_mock import ANY

from okdata.sdk import SDK
from okdata.sdk.sdk import TimeoutHTTPAdapter


def test_content_type(requests_mock):
    client = SDK()
    payload = {"foo": "bar"}
    endpoint = "mock://api.com/foo"

    for method in ["patch", "post", "put"]:
        getattr(requests_mock, method)(endpoint)
        getattr(client, method)(endpoint, payload)

        req = requests_mock.last_request

        assert "Content-Type" in req.headers
        assert req.headers["Content-Type"] == "application/json"
        assert req.json() == payload


def test_read_timeout(monkeypatch, requests_mock):
    # Don't wait for as long as the default timeout.
    monkeypatch.setattr(
        TimeoutHTTPAdapter,
        "send",
        lambda self, request, **kwargs: HTTPAdapter.send(
            self, request, **{**kwargs, "timeout": 0.1}
        ),
    )

    # A server that accepts connections, but never answers.
    with socket.create_server(("127.0.0.1", 0)) as server:
        url = "http://127.0.0.1:{}/".format(server.getsockname()[1])
        requests_mock.register_uri(ANY, url, real_http=True)

        with pytest.raises(ReadTimeout):
            SDK().post(url, {})

        # The request wasn't sent again, so only one connection was made.
        server.setblocking(False)
        server.accept()
        with pytest.raises(BlockingIOError):
            server.accept()
