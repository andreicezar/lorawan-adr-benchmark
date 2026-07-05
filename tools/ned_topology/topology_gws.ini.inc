# AUTO-GENERATED — canonical GW positions, selected by ${ngw}
#   ngw==1 -> centre (0,0);  ngw>=2 -> ring of radius R_gw.
**.loRaGW[*].**.initialX = ${ngw} == 1 ? 0m : 2000m * cos(2 * 3.141592653589793 * ancestorIndex(1) / ${ngw})
**.loRaGW[*].**.initialY = ${ngw} == 1 ? 0m : 2000m * sin(2 * 3.141592653589793 * ancestorIndex(1) / ${ngw})
**.loRaGW[*].**.initialZ = 0m
