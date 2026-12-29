# Security

## Read-only profile

MCP and CLI check a fixed allowlist. A positive read hint alone grants nothing.
There is no profile switch for writes. Toolset selection can only narrow access.
Offline file readers can still inspect local files accessible to the process.
Only use trusted clients and authorized data. Setup commands change local
installation files separately. The raw bridge sockets remain outside this policy.

## The control socket

The Remote Script opens a TCP socket on `127.0.0.1:9877` so the MCP server can send
commands to Ableton Live. There is no authentication on this socket. Any local
process can connect to it and drive Live while the script is loaded.

To keep this safe:

- The socket binds to loopback (`127.0.0.1`) by default, so it is not reachable from
  the network. Do not change the bind address to a public interface and do not
  forward the port.
- The bind address can be overridden with the `ABLETON_MCP_HOST` environment
  variable for advanced setups. Only do this if you understand the exposure and have
  other controls in place.

## Optional local services

The Max for Live companion uses loopback port 9878. The optional AgentBridge
co-host uses 9890 for AgentBridge and 9877 for Full LOM. Treat these as
local control channels. Keep them off public network interfaces and use trusted
clients only. Direct local connections do not pass through the MCP policy.

## Reporting a vulnerability

Open a private security advisory on the GitHub repository, or a regular issue if the
report is not sensitive.
