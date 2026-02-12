# ipcalc — IP Address Calculator

## Quick Reference

| Command | Description |
|---------|-------------|
| `ipcalc info <cidr>` | Network info (address, mask, hosts) |
| `ipcalc convert <ip>` | IP to decimal/hex/binary |
| `ipcalc subnet <cidr> -p <prefix>` | Split into subnets |
| `ipcalc contains <cidr> <ip>` | Check IP membership (exit 0=yes, 1=no) |
| `ipcalc range-to-cidr <start> <end>` | Range to CIDR blocks |
| `ipcalc merge <cidr> [cidr...]` | Collapse overlapping CIDRs |
| `ipcalc list <cidr> [-n N]` | List host addresses |

## Common Patterns

```bash
# Get usable host count for a subnet
ipcalc info 10.0.0.0/24 --json | jq .usable_hosts

# Check if IP is private
ipcalc convert 172.16.5.1 --json | jq .is_private

# Split /16 into /24s and count
ipcalc subnet 10.0.0.0/16 -p 24 --json | jq .count
```

## JSON Output
All commands accept `--json`. Output is a single JSON object.

## Exit Codes
- 0: Success (for `contains`: IP is in network)
- 1: Error or `contains` returns false
