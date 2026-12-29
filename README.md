# IPMan v1.0.0

A lightweight, offline IP addressing toolkit for Linux, FreeBSD and Windows.
Requires **Python 3.9+**. No third-party runtime dependencies, internet access,
administrator privileges, or external frontend assets required.

## Quick start (no installation)

From the extracted project directory:

```sh
python3 -m ipman 192.168.10.45/27
python3 -m ipman convert 0xC0A80101
python3 -m ipman web
```

Open http://127.0.0.1:8080 in your browser. Stop the server with Ctrl+C.
On Windows use `py -3 -m ipman web` (or `python -m ipman web`).
The HTTP server only listens on loopback; it is not intended for public deployment.
Use `--port 8081` if 8080 is occupied.

## Install on Linux / FreeBSD

The included standard-library installer copies the package to a user-owned
location and creates a launcher in ~/.local/bin. No pip or build dependencies
are required.

```sh
python3 install.py
export PATH="$HOME/.local/bin:$PATH"
ipman --version
ipman 192.168.10.45/27
```

Add the export to your shell startup file if necessary. To uninstall, run
`python3 install.py --uninstall` from the extracted source directory.
Alternatively, the project supports standard package installation using
`python3 -m pip install .` inside a virtual environment. For offline pip
installation, setuptools (>=61) and the wheel build tooling must already be
installed; use `--no-build-isolation --no-deps`.

A portable zipapp can be created with `python3 build.py`. Run it using
`python3 ipman.pyz` (Windows: `py -3 ipman.pyz`). No extraction or installation
is needed for the zipapp.

## Commands

| Command | Example |
|---|---|
| Subnet | `ipman 192.168.10.45/27` |
| Dotted mask | `ipman subnet 192.168.10.45 255.255.255.224` |
| IPv6 subnet | `ipman subnet 2001:db8::1/64` |
| Convert | `ipman convert 192.168.1.1` |
| Hex to IP | `ipman convert 0xC0A80101` |
| Decimal to IP | `ipman convert 3232235777` |
| Binary to IP | `ipman convert 0b11000000101010000000000100000001` |
| Explicit input | `ipman convert 1234 --from hex --family 4` |
| Numeric IPv6 | `ipman convert 1 --family 6` |
| Host list | `ipman hosts 192.168.1.0/24 --limit 20 --offset 0` |
| All addresses | `ipman hosts 192.168.1.0/24 --all` |
| Membership | `ipman contains 192.168.1.0/24 192.168.1.25` |
| Overlap | `ipman overlap 192.168.1.0/24 192.168.1.128/25` |
| Split | `ipman split 192.168.1.0/24 --prefix 26` |
| Range | `ipman range 192.168.1.32 192.168.1.63` |
| Aggregate | `ipman aggregate 192.168.1.0/25 192.168.1.128/25` |
| Classify | `ipman classify 100.64.1.1` |
| Browser | `ipman web` |

Add `--json` to any calculation command for structured output.
Run `ipman --help` or `ipman convert --help` for option details.

## Conventions and limits

- Usable hosts refers to mathematical address eligibility, not occupancy.
  No scanning, DHCP lookup, DNS query or internet traffic is performed.
- IPv4 /31 includes both addresses (point-to-point convention);
  /32 includes one. Ordinary IPv4 subnets exclude network and broadcast.
- IPv6 has no broadcast. For host ranges, /0 through /126 exclude the
  subnet-router anycast address (first address); /127 includes both and
  /128 includes one. These are the Python ipaddress.hosts conventions.
- Numeric IPs use network byte order. Auto mode treats digits-only input
  as decimal; use 0x or --from hex for ambiguous hex. Use --family 6
  for small IPv6 numeric values. Explicit --from binary accepts grouped bits.
- Lists and split results are paginated (default 256, maximum 4096 per
  request). Offsets are zero-based. Use next_offset for the next page.
- CLI JSON preserves exact large integers. Browser API returns values larger
  than JavaScript's safe integer range as decimal strings; the browser's
  pagination offset field is limited to safe integers. Use the CLI for
  extremely large offsets.
- Address classification is provided by Python's local ipaddress module,
  which can vary across Python versions; it is not a current BGP or IANA
  assignment lookup. RFC1918, CGNAT and ULA checks are explicit.
- IPv6 zone identifiers are not supported. No interface or routing table is read.

## Code layout

```
ipman/
  cli.py             Argument parsing and output
  core/
    subnet.py        Network and host range calculations
    converter.py     Address representations
    validator.py     Input parsing
    network.py       Comparisons, aggregation, split and range
    ipv6.py          Address classification (both families)
    operations.py    Shared dispatch
  web/
    server.py        Local HTTP API
    static/          Vanilla HTML, CSS and JavaScript
tests/               Standard-library unit and integration tests
```

CLI and browser call the same core functions; there is no duplicated address
calculation logic in JavaScript. No build tools are necessary to run the source.

## Tests

```sh
python3 -m unittest discover -s tests -v
```
