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
- **[fts-xapian-rs](https://github.com/rmoriz/fts-xapian-rs)** — a Dovecot 2.4 FTS backend on Xapian, written in Rust

## Podcasting

- **[PODML](https://github.com/podml-spec/PODML)** — an XML vocabulary describing a whole audio programme: voices, spoken text, timing, mixing and delivery; the document is data, not code
- **[talkmaster](https://github.com/rmoriz/talkmaster)** — a Rust renderer that turns a PODML episode into speech, chapters, ad positions and encoded audio files

## External projects

Projects outside GitHub.

- **[radumschau.de](https://radumschau.de/)** — an automated podcast ([how it works](https://github.com/rmoriz/radumschau/blob/main/README_EN.md))
- **[@lisa_radieschen](https://social.entrypoint.sh/@lisa_radieschen)** — automated journalism on bicycle politics in Munich
- **[@radverkehr_muenchen](https://social.entrypoint.sh/@radverkehr_muenchen)** — a feed of reported infrastructure issues in Munich
- **[@schachnachrichten](https://social.entrypoint.sh/@schachnachrichten)** — a German chess news aggregator

## Recently shipped

<!-- recent:start -->
- **[microwave-development](https://github.com/rmoriz/microwave-development/releases/tag/v0.10.0)** — v0.10.0: Microwave Server 0.10.0 (2026-12-15)
- **[talkmaster](https://github.com/rmoriz/talkmaster/commit/bd018bc15e2f2e4b9089e688d35411d8f413fd5a)** — Release the duck quickly enough for a short outro tail (2026-12-14)
- **[whois](https://github.com/rmoriz/whois/releases/tag/v0.3.1)** — v0.3.1 (2026-12-07)
- **[microwave-development](https://github.com/rmoriz/microwave-development/releases/tag/v0.9.0)** — v0.9.0 (2026-12-06)
- **[vagrant-registry](https://github.com/rmoriz/vagrant-registry/commit/9c4f2477b70084ef755ca20493b260af4b4ec717)** — burn down the BeautifulRust clippy warnings (2026-12-05)
<!-- recent:end -->

## Stack

Rust · Ruby · Chef/Cinc · ACME/PKI · Postfix · Linux · DNS · self-hosted everything

## Elsewhere

GitHub [@rmoriz](https://github.com/rmoriz) · [roland@moriz.de](mailto:roland@moriz.de)
