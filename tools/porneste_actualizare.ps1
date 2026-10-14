# Porneste tools/ruleaza_actualizare.sh (P6, 2026-10-05) intr-o fereastra separata si tine
# calculatorul treaz cat ruleaza: SetThreadExecutionState cere sistemului sa nu intre in repaus
# numai cat traieste acest proces (nu schimba setarile de energie). Capacul inchis tot adoarme.
#   Start-Process powershell.exe -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','\\wsl.localhost\ubuntu-22.04\home\andrei\dev\tools\porneste_actualizare.ps1'
$sig = '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
$k = Add-Type -MemberDefinition $sig -Name Treaz -Namespace Adropt -PassThru
$null = $k::SetThreadExecutionState([uint32]2147483649)   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
$host.UI.RawUI.WindowTitle = "ADRopt P6 - simulari in curs (nu inchide)"
Write-Host "Jurnal: ~/dev/rezultate/flora/redus/actualizare.log"
wsl.exe -d ubuntu-22.04 -- bash /home/andrei/dev/scripturi/tools/ruleaza_actualizare.sh
$null = $k::SetThreadExecutionState([uint32]2147483648)   # ES_CONTINUOUS: renunta la cerere
$host.UI.RawUI.WindowTitle = "ADRopt P6 - gata"
Write-Host "Gata. Fereastra se poate inchide."
Read-Host "Enter pentru inchidere"
