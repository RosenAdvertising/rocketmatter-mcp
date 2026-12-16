"""Exercise the real setup entry point with HTTP requests in memory."""

import builtins
from errno import EADDRINUSE
from unittest.mock import Mock
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest

from rocketmatter_mcp import oauth_callback
from rocketmatter_mcp.setup import oauth_flow as setup_flow


@pytest.mark.parametrize(
    "redirect",
    [
        "https://attacker.example/callback",
        "http://localhost:8124/callback",
        "http://[::1]:8124/callback",
        "https://127.0.0.1:8124/callback",
        "http://127.0.0.1:8124/callback?query=1",
        "http://127.0.0.1:8124//path",
        "http://127.0.0.1:8124/path?",
        "http://127.0.0.1:8124/path#",
    ],
)
def test_real_setup_refuses_unowned_or_unsupported_callback(
    configure, redirect, capsys, monkeypatch
):
    exchange = configure(redirect)
    bind = Mock(side_effect=AssertionError("must reject before binding"))
    monkeypatch.setattr(oauth_callback, "HTTPServer", bind)
    with pytest.raises(SystemExit) as error:
        setup_flow.main()
    assert error.value.code == 1
    exchange.assert_not_called()
    bind.assert_not_called()
    captured = capsys.readouterr()
    output = captured.out + captured.err
    assert (
        "Register an HTTP loopback redirect with the vendor using 127.0.0.1" in output
    )
    assert "response_type=code" not in output
    assert "attacker.example" not in output


def test_real_setup_bind_failure_does_not_advertise_authorization(
    configure, capsys, monkeypatch
):
    exchange = configure("http://127.0.0.1:8124/callback")
    listen = Mock(side_effect=OSError(EADDRINUSE, "Address already in use"))
    monkeypatch.setattr(oauth_callback, "HTTPServer", listen)
    with pytest.raises(SystemExit) as error:
        setup_flow.main()
    assert error.value.code == 1
    listen.assert_called_once()
    assert listen.call_args.args[0] == ("127.0.0.1", 8124)
    exchange.assert_not_called()
    captured = capsys.readouterr()
    assert "response_type=code" not in captured.out
    assert "could not receive a valid OAuth callback" in captured.out + captured.err


@pytest.mark.parametrize("callback_path", ["/callback", "/custom/oauth/return"])
@pytest.mark.parametrize("returned_state", ["matching", "wrong", "missing"])
def test_real_setup_http_callback_end_to_end(
    configure, monkeypatch, returned_state, callback_path, callback_http
):
    redirect = f"http://127.0.0.1:8124{callback_path}"
    exchange = configure(redirect)
    original_print = builtins.print

    def observe_print(*args, **kwargs):
        if len(args) == 1 and "response_type=code" in args[0]:
            # Setup must own the requested listener before advertising the URL.
            (listener,) = callback_http
            assert listener.address == ("127.0.0.1", 8124)
            assert not listener.closed
            params = parse_qs(urlsplit(args[0]).query)
            assert params["redirect_uri"] == [redirect]
            assert len(params["state"][0]) >= 43
            query = {"code": "dummy-code"}
            if returned_state == "matching":
                query["state"] = params["state"][0]
            elif returned_state == "wrong":
                query["state"] = "wrong"
            listener.pending.append(callback_path + "?" + urlencode(query))
        original_print(*args, **kwargs)

    monkeypatch.setattr(builtins, "print", observe_print)
    if returned_state == "matching":
        setup_flow.main()
        exchange.assert_called_once_with("dummy-code", redirect, "dummy", "dummy")
    else:
        with pytest.raises(SystemExit) as error:
            setup_flow.main()
        assert error.value.code == 1
        exchange.assert_not_called()

    (listener,) = callback_http
    assert listener.closed and not listener.pending
    (response,) = listener.responses
    assert response.startswith(
        b"HTTP/1.0 200 " if returned_state == "matching" else b"HTTP/1.0 400 "
    )
    assert b"dummy-code" not in response
