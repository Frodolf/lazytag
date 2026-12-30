"""Nur explizit lokale HTTP-Ziele — keine Weiterleitungen, kein Proxy aus der Umgebung."""

from __future__ import annotations

import ipaddress
from urllib.parse import urlparse

_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


class LocalityError(ValueError):
    """URL verweist nicht auf einen erlaubten lokalen Endpunkt."""


def assert_local_base_url(url: str) -> None:
    """
    Basis-URL muss http(s) auf Loopback sein.
    Kein Hostname außerhalb localhost/127.0.0.1/::1.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise LocalityError(f"Unzulässiges URL-Schema: {parsed.scheme!r}")
    host = (parsed.hostname or "").lower()
    if host in _LOCAL_HOSTS:
        return
    try:
        addr = ipaddress.ip_address(host)
    except ValueError as exc:
        raise LocalityError(f"Nicht-lokaler Host nicht erlaubt: {host!r}") from exc
    if not addr.is_loopback:
        raise LocalityError(f"Nicht-lokaler Host nicht erlaubt: {host!r}")


def local_httpx_client(timeout_s: float):
    """httpx-Client ohne Umgebungs-Proxy und ohne Redirects."""
    import httpx

    return httpx.Client(
        timeout=timeout_s,
        follow_redirects=False,
        trust_env=False,
    )