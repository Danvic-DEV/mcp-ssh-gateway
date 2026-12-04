"""Client IP allowlist (ALLOWED_IPS): parsing and matching. No network access and no server import."""
import ipaddress
from typing import Iterable, Optional, Tuple


def parse_allowed_ips(value: Optional[str], name: str = "ALLOWED_IPS") -> Tuple[ipaddress._BaseNetwork, ...]:
    """Parse a comma separated list of IPs and CIDR ranges (IPv4 or IPv6). Unset, empty or blank means no restriction: an empty tuple.
    A single address becomes a /32 (IPv4) or /128 (IPv6). Raises ValueError naming the bad entry; an invalid list must never silently allow everything."""
    if value is None:
        return ()
    nets = []
    for raw in value.split(","):
        entry = raw.strip()
        if not entry:
            continue
        try:
            nets.append(ipaddress.ip_network(entry, strict=False))
        except ValueError as ex:
            raise ValueError(f"{name} entry {entry!r} is not an IP address or CIDR range") from ex
    return tuple(nets)


def ip_allowed(client_ip: Optional[str], networks: Iterable[ipaddress._BaseNetwork]) -> bool:
    """True when there is no restriction (no networks) or client_ip is inside one of them. With a restriction, a missing or unparseable client IP is refused."""
    networks = tuple(networks)
    if not networks:
        return True
    try:
        addr = ipaddress.ip_address((client_ip or "").strip())
    except ValueError:
        return False
    candidates = [addr]
    mapped = getattr(addr, "ipv4_mapped", None)
    if mapped is not None:
        candidates.append(mapped)                       # a dual-stack listener shows an IPv4 client as ::ffff:a.b.c.d
    return any(a.version == n.version and a in n for a in candidates for n in networks)


def _in_any(addr, networks) -> bool:
    mapped = getattr(addr, "ipv4_mapped", None)
    cands = [addr] + ([mapped] if mapped is not None else [])
    return any(a.version == n.version and a in n for a in cands for n in networks)


def client_ip_from(direct_ip: Optional[str], forwarded_for: str, trusted_proxies: Iterable[ipaddress._BaseNetwork]) -> Optional[str]:
    """The IP to check against the allowlist. Behind a reverse proxy the direct connection is the proxy, so when (and only when) the direct peer is a
    trusted proxy, X-Forwarded-For is read from the RIGHT: each trusted proxy appends the address it saw, so the rightmost entry that is not itself a
    trusted proxy is the real client. Entries to its left can be forged by the caller and are ignored. From any other peer the header is ignored.
    A forwarded entry that is not an IP address returns None (the caller then fails closed). No header from a trusted proxy returns the proxy's own address."""
    trusted = tuple(trusted_proxies)
    if not trusted or not direct_ip:
        return direct_ip
    try:
        peer = ipaddress.ip_address(direct_ip.strip())
    except ValueError:
        return direct_ip
    if not _in_any(peer, trusted):
        return direct_ip
    entries = [e.strip() for e in (forwarded_for or "").split(",") if e.strip()]
    if not entries:
        return direct_ip
    for raw in reversed(entries):
        try:
            addr = ipaddress.ip_address(raw)
        except ValueError:
            return None
        if not _in_any(addr, trusted):
            return str(addr)
    return entries[0]
