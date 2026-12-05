### Agentic engineering, Rust and Ruby, infrastructure, SRE

**Contract work:** agentic engineering — MCP servers, tool interfaces, autonomous pipelines — and the infrastructure underneath: Rust, Ruby, ACME/PKI, Chef/Cinc migrations, SRE/DevOps/Container/k8s/IP-networking → [roland@moriz.de](mailto:roland@moriz.de)

**30 years programming:** employee at Amazon; contract work at Yahoo, Allianz, SAP and PSPDFKit

The projects below are built that way: behavioral specs and tests first, agents writing the implementation, review staying with me.

## Now

- **[whois](https://github.com/rmoriz/whois)** — a behaviour-compatible Rust port of the Debian whois client, byte-identical output plus an RDAP mode
- **[git-time](https://github.com/rmoriz/git-time)** — git with verifiable RFC 3161 timestamps
- **[bird-mcp](https://github.com/rmoriz/bird-mcp)** — an MCP server for the BIRD routing daemon, via local birdc or SSH
- **[dns-persist-01-example-rust](https://github.com/rmoriz/dns-persist-01-example-rust)** — ACME dns-persist-01 challenge where the validation record derives from account, domain and CA instead of a per-order token
- **[microwave-development](https://github.com/rmoriz/microwave-development)** — a Chef Infra server implementation in Rust
- **[cinc-mirror](https://github.com/rmoriz/cinc-mirror)** — mirrors Cinc packages to GHCR as OCI artifacts, verifying each package against its published hash
- **[vagrant-registry](https://github.com/rmoriz/vagrant-registry)** — read-only Vagrant box registry; one handler serves catalog JSON both as a Cloudflare Worker and as a container
- **[netbird-embed-rs](https://github.com/rmoriz/netbird-embed-rs)** — a WireGuard mesh node embedded into a Rust application through Go c-shared FFI

## External projects

Projects outside GitHub.

- **[radumschau.de](https://radumschau.de/)** — an automated podcast ([how it works](https://github.com/rmoriz/radumschau/blob/main/README_EN.md))
- **[@lisa_radieschen](https://social.entrypoint.sh/@lisa_radieschen)** — automated journalism on bicycle politics in Munich
- **[@radverkehr_muenchen](https://social.entrypoint.sh/@radverkehr_muenchen)** — a feed of reported infrastructure issues in Munich
- **[@schachnachrichten](https://social.entrypoint.sh/@schachnachrichten)** — a German chess news aggregator

## Recently shipped

<!-- recent:start -->
- **[vagrant-registry](https://github.com/rmoriz/vagrant-registry/commit/9c4f2477b70084ef755ca20493b260af4b4ec717)** — burn down the BeautifulRust clippy warnings (2026-12-05)
- **[microwave-development](https://github.com/rmoriz/microwave-development/releases/tag/v0.8.0)** — v0.8.0 (2026-12-04)
- **[whois](https://github.com/rmoriz/whois/releases/tag/v0.3.0)** — v0.3.0 (2026-11-30)
- **[whois](https://github.com/rmoriz/whois/releases/tag/v0.2.0)** — v0.2.0 (2026-11-30)
- **[bird-mcp](https://github.com/rmoriz/bird-mcp/commit/f916426f4a5b915348117612eea93ae74d0fbe1b)** — Pass provider API keys into the lab only when they are set (2026-11-29)
<!-- recent:end -->

## Stack

Rust · Ruby · Chef/Cinc · ACME/PKI · Postfix · Linux · DNS · self-hosted everything

## Elsewhere

GitHub [@rmoriz](https://github.com/rmoriz) · [roland@moriz.de](mailto:roland@moriz.de)
