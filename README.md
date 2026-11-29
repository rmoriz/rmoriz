### Rust and Ruby, infrastructure, SRE

Verifiable git timestamps, ACME challenges that survive a restart, Chef Infra in Rust, a package mirror that verifies every download against its published hash. Small tools, self-hosted, no vendor in the middle.

**Contract work:** scoped projects on Rust, Ruby, ACME/PKI, Chef/Cinc migrations, SRE and hardened self-hosted setups → [roland@moriz.de](mailto:roland@moriz.de)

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

- **[radumschau.de](https://radumschau.de/)** — an automated podcast
- **[@lisa_radieschen](https://social.entrypoint.sh/@lisa_radieschen)** — automated journalism on bicycle politics in Munich
- **[@radverkehr_muenchen](https://social.entrypoint.sh/@radverkehr_muenchen)** — a feed of reported infrastructure issues in Munich
- **[@schachnachrichten](https://social.entrypoint.sh/@schachnachrichten)** — a German chess news aggregator

## Recently shipped

<!-- recent:start -->
- **[whois](https://github.com/rmoriz/whois/commit/54077f476fa52befa31edf2e5ec7c5dec10c2062)** — debian: add fish completions (2026-11-29)
- **[bird-mcp](https://github.com/rmoriz/bird-mcp/commit/468d78390f3e47b69ac1be4e8cdb6bb23bd73372)** — Reword the sponsor note (2026-11-27)
- **[git-time](https://github.com/rmoriz/git-time/releases/tag/v0.3.1)** — v0.3.1 (2026-11-25)
- **[vagrant-registry](https://github.com/rmoriz/vagrant-registry/commit/0c092ca1ed363d9891e68961ddae44a65162566f)** — cache catalogs at the edge, not in the browser (2026-11-24)
- **[git-time](https://github.com/rmoriz/git-time/releases/tag/v0.3.0)** — v0.3.0 (2026-11-23)
<!-- recent:end -->

## Stack

Rust · Ruby · Chef/Cinc · ACME/PKI · Postfix · Linux · DNS · self-hosted everything

## Elsewhere

GitHub [@rmoriz](https://github.com/rmoriz) · [roland@moriz.de](mailto:roland@moriz.de)
