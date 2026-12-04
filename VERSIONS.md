# Versions and provenance

| Component | Version used | In this repository |
|---|---|---|
| ns-3 | 3.45 | not included (upstream); `install.sh` adds our parts to it |
| ns-3 LoRaWAN module | signetlabdei/lorawan v0.3.5, commit `9abb0a0` (it declares ns-3.46.1; we build it on 3.45) | `ns3/lorawan/`, with our changes |
| OMNeT++ | 6.2.0 | not included |
| INET | 4.4.2 | not included; expected at `../inet4.4` next to `flora/` |
| FLoRa | base flora-1.1.0 (florasim/flora) | `flora/`, with our changes |
| AFLoRa | lluiscas/AFLoRa v0.9, commit `9b1a049` (Casals, Gomez, Vidal, *Sensors* 21(19):6478, 2021) | mechanisms ported into our FLoRa |

## Which versions install.sh accepts

| Component | Accepted | Why |
|---|---|---|
| ns-3 | 3.45 | every ns-3 result in this repository comes from it |
| ns-3 | 3.46.1 | the version our module's release declares (`ns3/lorawan/NS3-VERSION`: lorawan v0.3.4 declared 3.45, v0.3.5 declares 3.46.1); our module and scenarios build there too (checked 2026-12-04), but no result here comes from it |
| FLoRa | flora-1.1.0 | `flora/src/` is a complete tree on that base. From 1.2.0 on, upstream changed the MAC, gateway, radio, PHY and energy sources (13 files in 1.2.0, 27 by 1.3.2) and finds INET through `INET_ROOT` instead of `../inet4.4` |
| INET | 4.4.x (4.4.2 tested) | flora-1.1.0 builds against INET 4.4 |
| OMNeT++ | 6.x (6.2.0 tested) | INET 4.4 needs OMNeT++ 6 |

Anything else is refused unless `--force` is given. The lists sit at the top of `install.sh`; the ns-3.46.1
entry is read from `ns3/lorawan/NS3-VERSION`.

## ns-3 LoRaWAN module: what we changed

Relative to signetlabdei/lorawan `9abb0a0`:

- **New:** `model/adr-opt-component.{cc,h}` (ADRopt, Algorithm 1 of Coutaud et al., with the
  corrections studied: 1% duty-cycle budget in the search, adaptive margin η, retransmission floor t,
  power guard r, the paper's power rule, decision cadence), `model/fec-encoder-app.{cc,h}`,
  `model/fec-decoder-component.{cc,h}`, `model/fec-header.{cc,h}`, `model/gf256.{cc,h}` and
  `helper/fec-helper.{cc,h}` (inter-packet FEC over GF(256)).
- **Modified:** `model/adr-component.{cc,h}`, `model/class-a-end-device-lorawan-mac.{cc,h}`,
  `model/end-device-lorawan-mac.{cc,h}`, `model/network-server.{cc,h}`, `model/gateway-lora-phy.cc`,
  `model/simple-end-device-lora-phy.cc`, `model/simple-gateway-lora-phy.cc`,
  `model/correlated-shadowing-propagation-loss-model.cc`, `test/lorawan-test-suite.cc`,
  `CMakeLists.txt`: the hooks these features need in the MAC, PHY, network server and shadowing model,
  and their tests.

The 1% device duty cycle is upstream behaviour: the EU region (the default) configures the
868.0–868.6 MHz sub-band at 1% and the end-device MAC enforces it.

## FLoRa: what we changed

Relative to flora-1.1.0:

- **ADRopt** in the network server (`LoRa/NetworkServerApp.{cc,h,ned}`), with the same corrections as
  in ns-3.
- **Inter-packet FEC over GF(256)**: encoder in `LoRaApp/SimpleLoRaApp`, decoder `LoRa/FecDecoder.{cc,h}`
  and `LoRa/Gf256.{cc,h}`. The decoder window was capped at 32 sources until 2026-10-12; the sources here
  carry the fix (window up to 128, coefficients derived from (base, k) as in ns-3, server-side payload
  check `FEC_gf256_payload_mismatch`). See `flora/fec128/README.txt` and `docs/ADROPT_HISTORY.md` S15.
- **Device duty cycle**, ported from AFLoRa (where it is always on, with a fixed per-SF time-off):
  here optional, `LoRaMac.dutyCycleEnabled` (default false) and `dutyCyclePercent`, together with
  AFLoRa-inspired MAC queueing and retransmission helpers in `LoRa/LoRaMac.{cc,h,ned}`. Original FLoRa
  enforces a duty cycle only on the gateway (`LoRaGWMac`).
- Compared with a pristine flora-1.3.2 checkout, other files differ too: the message definitions
  (`LoRaMacFrame.msg`, `LoRaTagInfo.msg`, `LoRaAppPacket.msg`), `LoRaGWMac`, `LoRaGWRadio`,
  `PacketForwarder`, `LoRaPhy/*`, `LoRaEnergyConsumer` and the `*Serializer.cc` files. Part of that is
  upstream evolution between 1.1.0 and 1.3.2, part is the support the features above need; the list
  above is what we added.

## Known differences between the two simulators (kept, documented)

- **Capture threshold at SF12:** about 1 dB in FLoRa (measured), about 6 dB in ns-3 (theoretical);
  delivery rates are comparable across simulators, raw collision counts are not.
- **Downlink:** FLoRa sends the ADR command only in RX1 (the uplink's channel and SF); ns-3 tries RX1,
  then RX2 on a dedicated channel. Under saturation FLoRa devices stay at SF12.
- **Repeatability:** FLoRa multi-device runs under heavy contention do not always reproduce themselves
  bit for bit; single-device runs do.
