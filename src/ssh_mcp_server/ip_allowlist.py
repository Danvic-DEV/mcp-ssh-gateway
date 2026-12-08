"""IP allowlist enforcement for mcp-ssh-gateway (FR-001 through FR-011)."""

import ipaddress
import logging
import os
from typing import List, Optional, Union

logger = logging.getLogger(__name__)


def _parse_allowed_ips(raw: str) -> List[Union[ipaddress.IPv4Network, ipaddress.IPv6Network]]:
    """Parse the ALLOWED_IPS environment variable into a list of networks.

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
                f"ALLOWED_IPS contains invalid entry '{entry}': {exc}"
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


def check_allowed_ips(request, allowed_networks):
    """Return ``True`` if the request is allowed by the allowlist.

    Logs refused requests at WARNING level with the client address; never logs
    credentials or tokens (FR-005).  Returns ``True`` when no restriction is
    configured (FR-002).
    """
    if not allowed_networks:
        return True  # FR-002

    client_addr = get_client_address(request)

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
