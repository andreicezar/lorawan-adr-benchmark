2026-10-12: copie a ~/dev/omnet/flora/src cu corectia ferestrei FEC (ADROPT_HISTORY.md S15):
- FecDecoder: MAX_WINDOW 32 -> 128; coeficientii unui cadru codat derivati din (baza, k), ca in ns-3
  (FecEncoderApp::DeriveCoefficients); toate cele k surse intra in ecuatie.
- SimpleLoRaApp::sendFecCodedFrame: combina toate cele k surse cu aceiasi coeficienti (fara masca de
  32 de biti si fara citirea coefs[i] dincolo de vector).
- NetworkServerApp: verifica fiecare sursa refacuta fata de sarcina utila determinista a
  encoderului; scalarul FEC_gf256_payload_mismatch trebuie sa fie 0.
Sursele originale (~/dev/omnet/flora/src) raman neatinse: modificarea pe loc a fost refuzata de
verificarea automata; rularile corectate folosesc FLORA_SRC=~/dev/omnet/flora_fec128/src.
Build: cd ~/dev/omnet/flora_fec128/src && make MODE=release -j12
