"""One operation registry shared by both interfaces."""
from . import subnet, converter, network, ipv6

OPERATIONS = {
    "subnet": subnet.calculate,
    "convert": converter.convert,
    "hosts": subnet.hosts,
    "contains": network.contains,
    "overlap": network.overlap,
    "split": network.split,
    "range": network.ip_range,
    "aggregate": network.aggregate,
    "classify": ipv6.classify,
}
