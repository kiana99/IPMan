"""Command line interface. No calculations live here."""
import argparse
import json
import sys
from . import __version__
from .core.operations import OPERATIONS


def parser():
    p = argparse.ArgumentParser(prog="ipman", description="Offline IP addressing toolkit")
    p.add_argument("--version", action="version", version=f"IPMan {__version__}")
    commands = p.add_subparsers(dest="command", required=True)

    def command(name, help_text, *arguments):
        c = commands.add_parser(name, help=help_text)
        for arg in arguments:
            c.add_argument(arg)
        c.add_argument("--json", action="store_true", help="output JSON")
        return c

    s = command("subnet", "calculate network and host bounds", "value")
    s.add_argument("mask", nargs="?", help="optional IPv4 dotted mask")
    c = command("convert", "convert IP, hex, decimal or binary", "value")
    c.add_argument("--family", choices=["auto", "4", "6"], default="auto")
    c.add_argument("--from", dest="source", choices=["auto", "ip", "hex", "decimal", "binary"], default="auto")
    h = command("hosts", "list usable addresses (not live availability)", "value")
    h.add_argument("--all", dest="all_addresses", action="store_true", help="include all subnet addresses")
    command("contains", "check IP or subnet membership", "cidr", "value")
    command("overlap", "compare two networks", "first", "second")
    s = command("split", "split a subnet", "cidr")
    s.add_argument("--prefix", type=int, required=True)
    for c in (h, s):
        c.add_argument("--offset", type=int, default=0)
        c.add_argument("--limit", type=int, default=256)
    command("range", "cover an inclusive IP range with CIDRs", "first", "last")
    a = command("aggregate", "merge adjacent or duplicate CIDRs")
    a.add_argument("values", nargs="+")
    command("classify", "classify an IP address", "value")
    w = commands.add_parser("web", help="run the local browser interface")
    w.add_argument("--port", type=int, default=8080)
    return p


def show(result):
    for key, value in result.items():
        label = key.replace("_", " ").capitalize()
        if isinstance(value, list):
            print(f"{label}:")
            for item in value:
                print(f"  {item}")
        else:
            print(f"{label + ':':20} {'N/A' if value is None else value}")


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        parser().print_help()
        return 0
    if args[0] not in (*OPERATIONS, "web") and not args[0].startswith("-"):
        args.insert(0, "subnet")
    opts = vars(parser().parse_args(args))
    command = opts.pop("command")
    try:
        if command == "web":
            from .web.server import serve
            serve(opts["port"])
            return 0
        use_json = opts.pop("json")
        mask = opts.pop("mask", None)
        if mask is not None:
            if "/" in opts["value"]:
                raise ValueError("provide either CIDR or a separate netmask, not both")
            opts["value"] += "/" + mask
        result = OPERATIONS[command](**opts)
        if use_json:
            print(json.dumps(result, indent=2))
        else:
            show(result)
        return 0
    except (ValueError, OSError) as exc:
        print(f"ipman: {exc}", file=sys.stderr)
        return 2
