"""ipCalc-cli — IP address calculator for subnets, CIDR, ranges, and conversions."""

import ipaddress
import json
import sys

import click


def _output(data, as_json):
    if as_json:
        click.echo(json.dumps(data, indent=2))
    else:
        for k, v in data.items():
            click.echo(f"{k}: {v}")


@click.group()
@click.version_option()
def cli():
    """IP address calculator — subnets, CIDR, ranges, conversions."""
    pass


@cli.command()
@click.argument("cidr")
@click.option("--json", "as_json", is_flag=True, help="JSON output")
def info(cidr, as_json):
    """Show network info for a CIDR block (e.g. 192.168.1.0/24)."""
    try:
        net = ipaddress.ip_network(cidr, strict=False)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    if net.version == 4:
        data = {
            "network": str(net.network_address),
            "broadcast": str(net.broadcast_address),
            "netmask": str(net.netmask),
            "hostmask": str(net.hostmask),
            "prefix_length": net.prefixlen,
            "num_addresses": net.num_addresses,
            "usable_hosts": max(0, net.num_addresses - 2) if net.prefixlen < 31 else net.num_addresses,
            "first_host": str(net.network_address + 1) if net.prefixlen < 31 else str(net.network_address),
            "last_host": str(net.broadcast_address - 1) if net.prefixlen < 31 else str(net.broadcast_address),
            "is_private": net.is_private,
            "version": net.version,
        }
    else:
        data = {
            "network": str(net.network_address),
            "prefix_length": net.prefixlen,
            "num_addresses": str(net.num_addresses),
            "is_private": net.is_private,
            "version": net.version,
        }
    _output(data, as_json)


@cli.command()
@click.argument("ip")
@click.option("--json", "as_json", is_flag=True, help="JSON output")
def convert(ip, as_json):
    """Convert IP to decimal, hex, binary, and back."""
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        # Try parsing as integer
        try:
            addr = ipaddress.ip_address(int(ip))
        except (ValueError, OverflowError) as e:
            click.echo(f"Error: {e}", err=True)
            sys.exit(1)

    int_val = int(addr)
    if addr.version == 4:
        binary = format(int_val, "032b")
        binary_dotted = ".".join(binary[i:i+8] for i in range(0, 32, 8))
    else:
        binary = format(int_val, "0128b")
        binary_dotted = ":".join(binary[i:i+16] for i in range(0, 128, 16))

    data = {
        "ip": str(addr),
        "version": addr.version,
        "decimal": int_val,
        "hex": hex(int_val),
        "binary": binary_dotted,
        "is_private": addr.is_private,
        "is_loopback": addr.is_loopback,
        "is_multicast": addr.is_multicast,
        "is_link_local": addr.is_link_local,
    }
    _output(data, as_json)


@cli.command()
@click.argument("cidr")
@click.option("--new-prefix", "-p", type=int, required=True, help="New prefix length")
@click.option("--json", "as_json", is_flag=True, help="JSON output")
def subnet(cidr, new_prefix, as_json):
    """Divide a network into subnets."""
    try:
        net = ipaddress.ip_network(cidr, strict=False)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    if new_prefix <= net.prefixlen:
        click.echo(f"Error: new prefix /{new_prefix} must be longer than /{net.prefixlen}", err=True)
        sys.exit(1)

    subnets = list(net.subnets(new_prefix=new_prefix))
    if as_json:
        click.echo(json.dumps({
            "parent": str(net),
            "new_prefix": new_prefix,
            "count": len(subnets),
            "subnets": [str(s) for s in subnets],
        }, indent=2))
    else:
        click.echo(f"Splitting {net} into /{new_prefix} subnets ({len(subnets)} subnets):\n")
        for s in subnets:
            click.echo(f"  {s}")


@cli.command()
@click.argument("cidr")
@click.argument("ip")
@click.option("--json", "as_json", is_flag=True, help="JSON output")
def contains(cidr, ip, as_json):
    """Check if an IP is within a CIDR range."""
    try:
        net = ipaddress.ip_network(cidr, strict=False)
        addr = ipaddress.ip_address(ip)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    result = addr in net
    if as_json:
        click.echo(json.dumps({"network": str(net), "ip": str(addr), "contains": result}))
    else:
        click.echo(f"{'Yes' if result else 'No'} — {addr} is {'in' if result else 'not in'} {net}")
    sys.exit(0 if result else 1)


@cli.command()
@click.argument("start_ip")
@click.argument("end_ip")
@click.option("--json", "as_json", is_flag=True, help="JSON output")
def range_to_cidr(start_ip, end_ip, as_json):
    """Convert an IP range to CIDR blocks."""
    try:
        start = ipaddress.ip_address(start_ip)
        end = ipaddress.ip_address(end_ip)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    cidrs = list(ipaddress.summarize_address_range(start, end))
    if as_json:
        click.echo(json.dumps({
            "start": str(start),
            "end": str(end),
            "cidrs": [str(c) for c in cidrs],
        }, indent=2))
    else:
        for c in cidrs:
            click.echo(str(c))


@cli.command()
@click.argument("cidrs", nargs=-1, required=True)
@click.option("--json", "as_json", is_flag=True, help="JSON output")
def merge(cidrs, as_json):
    """Merge/collapse overlapping CIDR blocks."""
    try:
        networks = [ipaddress.ip_network(c, strict=False) for c in cidrs]
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    merged = list(ipaddress.collapse_addresses(networks))
    if as_json:
        click.echo(json.dumps({
            "input": [str(n) for n in networks],
            "merged": [str(m) for m in merged],
        }, indent=2))
    else:
        for m in merged:
            click.echo(str(m))


@cli.command("list")
@click.argument("cidr")
@click.option("-n", "--limit", type=int, default=None, help="Max hosts to list")
@click.option("--json", "as_json", is_flag=True, help="JSON output")
def list_hosts(cidr, limit, as_json):
    """List all host addresses in a CIDR block."""
    try:
        net = ipaddress.ip_network(cidr, strict=False)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    hosts = net.hosts()
    results = []
    for i, h in enumerate(hosts):
        if limit and i >= limit:
            break
        results.append(str(h))

    if as_json:
        click.echo(json.dumps({"network": str(net), "hosts": results, "truncated": limit is not None}))
    else:
        for h in results:
            click.echo(h)


if __name__ == "__main__":
    cli()
