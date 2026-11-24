# Timpul in aer al cadrelor si ciclul de functionare efectiv, din codul celor doua simulatoare:
#   ns-3: antet 9 B (MHDR 1 + FHDR 7 + FPort 1, fara MIC), +4 B antetul de codare; formula Semtech cu LDRO la
#         SF11-12 (LoraPhy); pauza ED = 100 x durata reala, pe sub-banda (LogicalLoraChannelHelper);
#   FLoRa: antetul MAC al ED-ului 17 B (LoRaMac.headerLength), +8 B antetul de codare; formula din
#         LoRaTransmitter::createTransmission (impartire intreaga, fara LDRO, 8 simboluri numarate de doua ori);
#         pauza ED = 99 x timpul din tabela LoRaMac::getDutyCycleTimeOff, oricare ar fi cadrul, numarata de la
#         inceputul emisiei (sendDataFrame o programeaza inainte de sendDown), deci ciclul real = durata / pauza;
#   limita ADRopt (ambele porturi): Semtech cu LDRO pentru 28 B.
import math

TABEL_FLORA = {7: 0.06175, 8: 0.1235, 9: 0.2058, 10: 0.3707, 11: 0.7414, 12: 1.4828}


def semtech(sf, b, ldro=True, cr=1):
    tsym = 2.0 ** sf / 125000.0
    de = 1 if (ldro and sf >= 11) else 0
    n = 8 + max(math.ceil((8.0 * b - 4 * sf + 28 + 16) / (4.0 * (sf - 2 * de))) * (cr + 4), 0)
    return (8 + 4.25 + n) * tsym


def flora(sf, b, cr=1):
    tsym = 2.0 ** sf / 125000.0
    n = 8 + ((8 * b - 4 * sf + 28 + 16) // (4 * sf)) * (cr + 4)     # impartire intreaga, ca in C++
    n = max(n, 8)
    return (8 + 4.25) * tsym + (8 + n) * tsym


print("SF | ns-3 24 B / 28 B (s) | FLoRa 32 B / 40 B (s) | FLoRa mai lung | limita ADRopt 28 B | "
      "ciclul real FLoRa fara / cu codare")
for sf in range(7, 13):
    n24, n28 = semtech(sf, 24), semtech(sf, 28)
    f32, f40 = flora(sf, 32), flora(sf, 40)
    pauza = 99 * TABEL_FLORA[sf]
    print("%2d | %.4f / %.4f | %.4f / %.4f | %+.0f%% / %+.0f%% | %.4f | %.2f%% / %.2f%%" % (
        sf, n24, n28, f32, f40, 100 * (f32 / n24 - 1), 100 * (f40 / n28 - 1), semtech(sf, 28),
        100 * f32 / pauza, 100 * f40 / pauza))
