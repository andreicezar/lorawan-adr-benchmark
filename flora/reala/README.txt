2026-10-17: copie a ~/dev/omnet/flora_fec128/src pentru desfasurarea reala din Glasgow (Citoni et al., IEEE
Sensors J. 22(17), 2022; documente/CITONI_RECONSTRUCTIE.md). Rularile FLoRa Citoni
(omnet/flora/simulations/ruleaza_citoni.sh) folosesc FLORA_SRC=~/dev/omnet/flora_reala/src; flora_fec128 ramane
biblioteca campaniei finale si a scenariilor agricol si Garlisi.

Ce adauga, totul optional (implicitul lasa calea originala neschimbata):
- LoRaApp/SimpleLoRaApp: traficul pe grupuri al lui Citoni. trafficMode "" (traficul FLoRa) / fix / uniform /
  rapid / rapid3 / zinoapte, cu trafficP1, trafficP2, trafficStart (primul pachet, absolut) si stopTime (niciun
  pachet nou de la acest moment). rapid = trafficP1 x ToA + trafficP2, cu ToA standard al cadrului de
  dataSize + 13 B la SF-ul curent (125 kHz, CR 4/5, LDRO la SF11-12), acelasi calcul ca TraficReal::TimpPeAer din
  ns-3 scratch/reale/reale.cc, deci aceleasi intervale in ambele simulatoare.
- LoRaPhy/LoRaLogNormalShadowing: umbrirea corelata a modulului lorawan din ns-3
  (CorrelatedShadowingPropagationLossModel: harta pe patratul emitatorului, kriging din cele 4 varfuri ale
  patratului receptorului), cu varfurile trase determinist (SplitMix64 + Box-Muller). Parametrii:
  correlatedSigma (dB, 0 = oprita), correlationDistance (110 m), shadowingSeed. Aceeasi realizare ca ns-3
  scratch/reale (--umbrire, --distCorelare, --samantaUmbrire) si lora_analysis/umbrire.py; se adauga peste
  sigma, care ramane umbrire noua la fiecare cadru.

Ce nu are: optiunile puse in flora_fec128 pe 2026-11-17 pentru Garlisi (SimpleLoRaApp.minIntervalPerSF,
LoRaMac.deferFsmEntryActions, LoRaMac.keepQueuedDuringDutyCycle). LoRa/LoRaMac.{cc,h,ned} sunt cele de dinainte,
identice cu scripturi/istoric/flora_fec128_inainte_garlisi_20261117/; SimpleLoRaApp e copia de acolo plus traficul
pe grupuri.

Verificat 2026-12-04 (diff -r fata de flora_fec128/src, fara fisierele generate): difera numai
LoRa/LoRaMac.{cc,h,ned}, LoRaApp/SimpleLoRaApp.{cc,h,ned} si LoRaPhy/LoRaLogNormalShadowing.{cc,h,ned}. ADRopt
(NetworkServerApp), decodorul FEC (FecDecoder, Gf256), codorul din SimpleLoRaApp, GW-ul (LoRaGWMac,
PacketForwarder) si restul surselor sunt identice. libflora.so e mai nou decat toate sursele.

Repo-ul public (sync_from_dev.sh): flora/reala/src are numai fisierele de aici care difera de flora_fec128/src;
flora/src cu ele copiate peste el da exact acest arbore. install.sh --flora-reala DIR il pune intr-un folder
separat (fisierele de proiect FLoRa + flora/src + flora/reala/src) si il compileaza cu --build. Verificat
2026-12-04 in rezultate/proba_instalare/ws110/flora_reala: aceleasi surse ca aici, compilat fara erori.

Build: cd ~/dev/omnet/flora_reala/src && make MODE=release -j4
