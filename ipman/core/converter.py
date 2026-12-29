"""Convert text addresses and unsigned numeric representations."""
import re
from .validator import address, as_address


def parse(value, family="auto", source="auto"):
    value = value.strip()
    if family not in ("auto", "4", "6"):
        raise ValueError("family must be auto, 4 or 6")
    if source not in ("auto", "ip", "hex", "decimal", "binary"):
        raise ValueError("invalid input format")
    if source == "auto":
        if value.lower().startswith("0x"):
            source = "hex"
        elif value.lower().startswith("0b"):
            source = "binary"
        elif "." in value or ":" in value:
            source = "ip"
        elif re.fullmatch(r"[0-9]+", value):
            source = "decimal"
        elif re.fullmatch(r"[0-9a-fA-F]+", value):
            source = "hex"
        else:
            raise ValueError("unrecognized IP or numeric representation")
    if source == "ip":
        ip = address(value)
        if family != "auto" and ip.version != int(family):
            raise ValueError("IP does not match the requested address family")
        return ip
    patterns = {
        "hex": (r"(?:0[xX])?([0-9a-fA-F]+)", 16, 8),
        "binary": (r"(?:0[bB])?([01]+)", 2, 32),
        "decimal": (r"([0-9]+)", 10, None),
    }
    if source == "binary":
        value = value.replace(".", "").replace(":", "").replace(" ", "")
    pattern, base, ipv4_width = patterns[source]
    match = re.fullmatch(pattern, value)
    if not match:
        raise ValueError(f"invalid {source} input")
    digits = match.group(1)
    # Bound conversion before int(), including on older Python versions.
    if len(digits) > {16: 32, 2: 128, 10: 39}[base]:
        raise ValueError("value exceeds maximum IPv6 representation width")
    number = int(digits, base)
    version = int(family) if family != "auto" else (
        6 if number > 0xffffffff or (ipv4_width and len(digits) > ipv4_width) else 4
    )
    return as_address(number, version)


def convert(value, family="auto", source="auto"):
    ip = parse(value, family, source)
    return {
        "ip": str(ip), "version": ip.version,
        "hexadecimal": "0x" + ip.packed.hex().upper(),
        "decimal": int(ip),
        "binary": ".".join(f"{byte:08b}" for byte in ip.packed) if ip.version == 4
                  else ":".join(f"{int.from_bytes(ip.packed[i:i+2], 'big'):016b}" for i in range(0, 16, 2)),
        "expanded": ip.exploded,
        "reverse_dns": ip.reverse_pointer,
    }
