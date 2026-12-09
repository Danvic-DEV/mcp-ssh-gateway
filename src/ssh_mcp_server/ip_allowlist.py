"""IP allowlist enforcement for mcp-ssh-gateway (FR-001 through FR-011)."""

import ipaddress
import logging
import os
from typing import List, Optional, Union

logger = logging.getLogger(__name__)


def _parse_allowed_ips(
    raw: str, setting: str = "ALLOWED_IPS"
) -> List[Union[ipaddress.IPv4Network, ipaddress.IPv6Network]]:
    """Parse the *setting* environment variable (ALLOWED_IPS by default) into a list of networks.

    Raises ValueError on any invalid entry (FR-008).  Returns an empty list
    when *raw* is unset, empty or blank (FR-002).
    """
    if not raw or not raw.strip():
        return []

    networks: List[Union[ipaddress.IPv4Network, ipaddress.IPv6Network]] = []
    for entry in raw.split(","):
        entry = entry.strip()
        if not entry:
            continue
        try:
            networks.append(_normalize_for_network(entry))
        except ValueError as exc:
            raise ValueError(
                f"{setting} contains invalid entry '{entry}': {exc}"
            ) from None

    return networks


def _normalize_for_network(s: str) -> Union[ipaddress.IPv4Network, ipaddress.IPv6Network]:
    """Normalize an IP/CIDR string so IPv4-mapped IPv6 addresses are treated as their IPv4 form (FR-010)."""
    # Strip any trailing slash for the address part.
    addr_str = s.split("/")[0] if "/" in s else s

    try:
        addr = ipaddress.ip_address(addr_str)
    except ValueError:
        raise ValueError(f"not a valid IP address or CIDR range") from None

    # IPv4-mapped IPv6 → plain IPv4 (FR-010).
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        s = str(addr.ipv4_mapped) + ("/" + "/".join(s.split("/")[1:]) if "/" in s else "")

    return ipaddress.ip_network(s, strict=False)


def get_client_address(request) -> Optional[str]:
    """Return the client address from the direct network connection (FR-006).

    IPv4-mapped IPv6 addresses are returned as their plain IPv4 form (FR-010).
    Returns ``None`` when the address is missing or cannot be parsed (FR-009).
    """
    if request.client and request.client.host:
        host = request.client.host
        try:
            addr = ipaddress.ip_address(host)
            if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
                return str(addr.ipv4_mapped)  # FR-010
        except ValueError:
            pass  # malformed → refused (FR-009)
        return host
    return None


def _parse_trusted_proxies(raw: str) -> List[Union[ipaddress.IPv4Network, ipaddress.IPv6Network]]:
    """Parse the TRUSTED_PROXIES environment variable into a list of networks (FR-007).

    Same format as ALLOWED_IPS.  Unset or blank means no trusted proxies.
    Raises ValueError naming TRUSTED_PROXIES and the bad entry (FR-008).
    """
    return _parse_allowed_ips(raw, "TRUSTED_PROXIES")


def _normalize_address(value: str) -> Optional[str]:
    """Return *value* as a plain IP address string, or ``None`` if it is not an IP address.

    IPv4-mapped IPv6 addresses come back in their IPv4 form (FR-010).
    """
    try:
        addr = ipaddress.ip_address(value.strip())
    except ValueError:
        return None
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        return str(addr.ipv4_mapped)
    return str(addr)


def _in_networks(address: str, networks) -> bool:
    """Return ``True`` if the (already valid) *address* lies in any of *networks*."""
    addr = ipaddress.ip_address(address)
    return any(addr in network for network in networks)


def _forwarded_for(request) -> Optional[str]:
    """Return the X-Forwarded-For header value of *request*, or ``None`` if absent."""
    headers = getattr(request, "headers", None)
    if not headers:
        return None
    for name in ("x-forwarded-for", "X-Forwarded-For"):
        value = headers.get(name)
        if isinstance(value, str):
            return value
    return None


def resolve_client_address(request, trusted_proxies=None) -> Optional[str]:
    """Return the client address, believing X-Forwarded-For only from trusted proxies (FR-007).

    Only a request whose direct connection is one of *trusted_proxies* has its
    header believed.  Each trusted proxy appends the address it saw, so the
    client is the rightmost entry that is not itself a trusted proxy; entries
    to its left were written by the caller and are ignored.  If every entry is
    a trusted proxy the leftmost is the client.  If the trusted proxy sent no
    header the client is the direct connection.  Returns ``None`` when an
    examined entry is not an IP address, so the request is refused (FR-009).
    """
    direct = get_client_address(request)
    if not trusted_proxies or direct is None:
        return direct

    direct_normalized = _normalize_address(direct)
    if direct_normalized is None or not _in_networks(direct_normalized, trusted_proxies):
        return direct  # not a trusted proxy: the header is not believed

    header = _forwarded_for(request)
    if header is None or not header.strip():
        return direct

    leftmost = None
    for entry in reversed(header.split(",")):
        client = _normalize_address(entry)
        if client is None:
            return None  # malformed entry in a trusted forwarded header (FR-009)
        if not _in_networks(client, trusted_proxies):
            return client
        leftmost = client
    return leftmost


def check_allowed_ips(request, allowed_networks, trusted_proxies=None):
    """Return ``True`` if the request is allowed by the allowlist.

    Logs refused requests at WARNING level with the client address; never logs
    credentials or tokens (FR-005).  Returns ``True`` when no restriction is
    configured (FR-002).
    """
    if not allowed_networks:
        return True  # FR-002

    client_addr = resolve_client_address(request, trusted_proxies)

    if client_addr is None:
        logger.warning("IP allowlist: request from address missing or invalid, refusing")
        return False

    try:
        addr = ipaddress.ip_address(client_addr)
    except ValueError:
        logger.warning(
            "IP allowlist: request from malformed address '%s', refusing", client_addr
        )
        return False

    for network in allowed_networks:
        if addr in network:
            return True

    logger.warning("IP allowlist: request from %s not in allowed list, refusing", client_addr)
    return False


# Module-level parsed networks so that an invalid entry stops the gateway at
# import time (FR-008).
_ALLOWED_IPS_NETWORKS = _parse_allowed_ips(os.environ.get("ALLOWED_IPS", ""))
_TRUSTED_PROXIES_NETWORKS = _parse_trusted_proxies(os.environ.get("TRUSTED_PROXIES", ""))
