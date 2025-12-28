# lorawan-adr-benchmark

Umbrella repository that pins simulator code via submodules and hosts analysis scripts.

## Structure
- `simulators/ns3`      : ns-3 LoRaWAN / ADRopt work (submodule)
- `simulators/flora`    : OMNeT++/FLoRa / ADRopt work (submodule)
- `scripts/`            : analysis, plotting, extractors
- `docs/`               : methodology, reproducibility notes

## Clone
```bash
git clone --recurse-submodules <THIS_REPO_URL>
```

## Update submodules
```bash
git submodule update --init --recursive
```
