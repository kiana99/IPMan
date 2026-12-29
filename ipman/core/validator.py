"""Shared input parsing."""
import ipaddress


def address(value):
    value = value.strip()
    if "%" in value:
        raise ValueError("IPv6 zone identifiers are not supported")
    return ipaddress.ip_address(value)


def network(value):
    if "%" in value:
        raise ValueError("IPv6 zone identifiers are not supported")
    return ipaddress.ip_network(value.strip(), strict=False)


def as_address(number, version):
    cls = ipaddress.IPv4Address if version == 4 else ipaddress.IPv6Address
    return cls(number)
