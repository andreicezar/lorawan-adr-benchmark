# AUTO-GENERATED — GW positions for the spread topology, selected by ${ngw}
**.loRaGW[*].**.initialX = ${ngw} == 1 ? 0m : 2000m * cos(2 * 3.141592653589793 * ancestorIndex(1) / ${ngw})
**.loRaGW[*].**.initialY = ${ngw} == 1 ? 0m : 2000m * sin(2 * 3.141592653589793 * ancestorIndex(1) / ${ngw})
**.loRaGW[*].**.initialZ = 15m
