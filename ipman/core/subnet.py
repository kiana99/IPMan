"""Subnet details and bounded address listing."""
import ipaddress
from .validator import network, as_address

MAX_PAGE = 4096


def host_bounds(net):
    first = int(net.network_address)
    last = int(net.broadcast_address)
    if net.version == 4 and net.prefixlen < 31:
        first += 1
        last -= 1
    elif net.version == 6 and net.prefixlen < 127:
        first += 1  # subnet-router anycast (ipaddress.hosts convention)
    return first, last


def calculate(value):
    net = network(value)
    ip = ipaddress.ip_interface(value.strip()).ip
    first, last = host_bounds(net)
    return {
        "address": str(ip),
        "version": net.version,
        "network": str(net.network_address),
        "cidr": str(net),
        "prefix_length": net.prefixlen,
        "netmask": str(net.netmask),
        "wildcard": str(net.hostmask) if net.version == 4 else None,
        "broadcast": str(net.broadcast_address) if net.version == 4 else None,
        "host_min": str(as_address(first, net.version)),
        "host_max": str(as_address(last, net.version)),
        "total_addresses": net.num_addresses,
        "usable_hosts": last - first + 1,
    }


def page_bounds(total, offset, limit):
    if offset < 0:
        raise ValueError("offset must be non-negative")
    if not 1 <= limit <= MAX_PAGE:
        raise ValueError(f"limit must be between 1 and {MAX_PAGE}")
    return min(total, offset + limit)


def hosts(value, offset=0, limit=256, all_addresses=False):
    net = network(value)
    first, last = (int(net.network_address), int(net.broadcast_address)) if all_addresses else host_bounds(net)
    total = last - first + 1
    end = page_bounds(total, offset, limit)
    return {
        "cidr": str(net), "total": total, "offset": offset,
        "next_offset": end if end < total else None,
        "addresses": [str(as_address(first + i, net.version)) for i in range(offset, end)],
    }
