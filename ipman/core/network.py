"""Network comparisons, splitting, aggregation and range conversion."""
import ipaddress
from .validator import address, network, as_address
from .subnet import page_bounds


def contains(cidr, value):
    net = network(cidr)
    if "/" in value:
        target = network(value)
        result = target.version == net.version and target.subnet_of(net)
    else:
        target = address(value)
        result = target in net
    return {"network": str(net), "target": str(target), "contains": result}


def overlap(first, second):
    a, b = network(first), network(second)
    result = a.version == b.version and a.overlaps(b)
    return {"first": str(a), "second": str(b), "overlap": result,
            "intersection": str(a if a.prefixlen >= b.prefixlen else b) if result else None}


def split(cidr, prefix, offset=0, limit=256):
    net = network(cidr)
    if not net.prefixlen <= prefix <= net.max_prefixlen:
        raise ValueError(f"new prefix must be between {net.prefixlen} and {net.max_prefixlen}")
    total = 1 << (prefix - net.prefixlen)
    end = page_bounds(total, offset, limit)
    step = 1 << (net.max_prefixlen - prefix)
    return {"network": str(net), "prefix": prefix, "total": total, "offset": offset,
            "next_offset": end if end < total else None,
            "subnets": [f"{as_address(int(net.network_address) + i * step, net.version)}/{prefix}"
                        for i in range(offset, end)]}


def ip_range(first, last):
    a, b = address(first), address(last)
    if a.version != b.version or int(a) > int(b):
        raise ValueError("range must use the same IP family and start <= end")
    return {"first": str(a), "last": str(b), "total": int(b) - int(a) + 1,
            "subnets": [str(n) for n in ipaddress.summarize_address_range(a, b)]}


def aggregate(values):
    nets = [network(value) for value in values]
    if not nets:
        raise ValueError("provide at least one network")
    result = [str(n) for version in (4, 6)
              for n in ipaddress.collapse_addresses(n for n in nets if n.version == version)]
    return {"subnets": result}
