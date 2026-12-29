"""Address classification (also useful for IPv4)."""
import ipaddress
from .validator import address

CGNAT = ipaddress.ip_network("100.64.0.0/10")
RFC1918 = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
ULA = ipaddress.ip_network("fc00::/7")


def classify(value):
    ip = address(value)
    return {
        "ip": str(ip), "version": ip.version,
        "rfc1918_private": any(ip in net for net in RFC1918),
        "cgnat_shared": ip in CGNAT,
        "ipv6_unique_local": ip in ULA,
        "global": ip.is_global,
        "private_or_special": ip.is_private,
        "loopback": ip.is_loopback,
        "link_local": ip.is_link_local,
        "multicast": ip.is_multicast,
        "unspecified": ip.is_unspecified,
        "reserved": ip.is_reserved,
    }
