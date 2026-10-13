# -*- coding: utf-8 -*-
"""Formulele LoRa folosite de analize, intr-un singur loc.

  toa(sf)               timpul de emisie al unui cadru (formula Semtech)
  flora_tx_currents()   curentul de emisie pe putere, din tabelul FLoRa (energyConsumptionParameters.xml)
  ns3_tx_current(tp)    curentul modelului liniar ns-3 (LinearLoraTxCurrentModel, eta = 0,10)

Cele doua modele de curent difera mult (ns-3: 4,9 mA la 2 dBm si 76 mA la 14 dBm; FLoRa: 24 si 44 mA),
deci energia ns-3 se recalculeaza cu tabelul FLoRa, ca ambele simulatoare sa foloseasca acelasi
amplificator (ns3.energy_per_device).
"""
import math
import xml.etree.ElementTree as ET
from functools import lru_cache

FLORA_ENERGY_XML = "/home/andrei/dev/omnet/flora/simulations/energyConsumptionParameters.xml"


def toa(sf, pl_bytes=28, bw=125000, n_pre=8, cr=1, crc=1, ih=0):
    """Timpul de emisie LoRa (s), formula Semtech. 28 B = 15 B de aplicatie + 13 B de antet LoRaWAN,
    ca in lucrarea originala; CRC, antet explicit, optimizarea pentru rate mici la SF11-12."""
    sf = int(sf)
    t_sym = (2 ** sf) / bw
    t_pre = (n_pre + 4.25) * t_sym
    de = 1 if sf >= 11 else 0
    num = 8 * pl_bytes - 4 * sf + 28 + 16 * crc - 20 * ih
    den = 4 * (sf - 2 * de)
    payload_sym = 8 + max(math.ceil(num / den) * (cr + 4), 0)
    return t_pre + payload_sym * t_sym


@lru_cache(maxsize=None)
def flora_tx_currents(xml=FLORA_ENERGY_XML):
    """{putere de emisie dBm: curent A} din tabelul de curenti FLoRa."""
    root = ET.parse(xml).getroot()
    return {int(e.get("txPower")): float(e.get("supplyCurrent")) / 1000.0
            for e in root.iter("txSupplyCurrent")}


def ns3_tx_current(tp):
    """Curentul de emisie al modelului liniar ns-3 (A): P / (3,3 V * 0,10) + 0,1 mA, P in W."""
    return (10 ** (tp / 10.0) / 1000.0) / (3.3 * 0.10) + 0.0001
