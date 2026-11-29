# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
# SNOWMAN Base – sjekk kva portar som slepp trafikk gjennom
#
# Køyr på Windows-PC-en (PowerShell):
#   powershell -ExecutionPolicy Bypass -File .\sjekk-portar.ps1
#   powershell -ExecutionPolicy Bypass -File .\sjekk-portar.ps1 -Namn snowman-fjellsatra.duckdns.org -Lokal 192.168.1.162
#
# Testen utanfrå er berre påliteleg når PC-en IKKJE er på same nett som basen. Mange ruterar slepper ikkje trafikk
# «rundt» seg sjølv (hairpin/NAT loopback). Kople PC-en til mobilen (delt mobilnett) og køyr skriptet på nytt.
#
# Rett oppsett: 2101 open utanfrå (NTRIP for maskinene). 8780, 22 og 9090 STENGDE utanfrå (berre lokalt / Tailscale).

param(
    [string]$Namn  = "snowman-fjellsatra.duckdns.org",   # det faste namnet (DuckDNS)
    [string]$Lokal = "192.168.1.162",                    # adressa til Pi-en på det lokale nettet
    [string]$Mountpoint = "FJELL",
    [int]$Ventetid = 3000                                # ms per port
)

$portar = @(
    @{ Port = 2101; Kva = "NTRIP (maskinene)";        Ute = "open"    },
    @{ Port = 8780; Kva = "Oppsettsida til Base";     Ute = "stengd"  },
    @{ Port = 22;   Kva = "SSH (kommandolinja)";      Ute = "stengd"  },
    @{ Port = 9090; Kva = "Cockpit";                  Ute = "stengd"  }
)

function Test-Port([string]$Vert, [int]$Port, [int]$Ms) {
    $c = New-Object System.Net.Sockets.TcpClient
    try {
        $t = $c.BeginConnect($Vert, $Port, $null, $null)
        if ($t.AsyncWaitHandle.WaitOne($Ms) -and $c.Connected) { $c.EndConnect($t); return $true }
        return $false
    } catch { return $false } finally { $c.Close() }
}

function Test-Ntrip([string]$Vert, [int]$Port, [string]$Mp) {
    # Hentar mountpoint-lista (sourcetable). Krev inga innlogging.
    $c = New-Object System.Net.Sockets.TcpClient
    try {
        $t = $c.BeginConnect($Vert, $Port, $null, $null)
        if (-not $t.AsyncWaitHandle.WaitOne($Ventetid)) { return "svarar ikkje" }
        $c.EndConnect($t)
        $s = $c.GetStream(); $s.ReadTimeout = 4000
        $req = [Text.Encoding]::ASCII.GetBytes("GET / HTTP/1.0`r`nUser-Agent: NTRIP SNOWMAN-portsjekk`r`n`r`n")
        $s.Write($req, 0, $req.Length)
        $buf = New-Object byte[] 8192; $txt = ""
        try { while (($n = $s.Read($buf, 0, $buf.Length)) -gt 0) { $txt += [Text.Encoding]::ASCII.GetString($buf, 0, $n); if ($txt -match "ENDSOURCETABLE") { break } } } catch {}
        if ($txt -match "STR;$Mp;") { return "OK – NTRIP-casteren svarar, og $Mp finst" }
        if ($txt -match "SOURCETABLE") { return "casteren svarar, men $Mp finst ikkje i lista" }
        if ($txt) { return "porten er open, men svaret er ikkje NTRIP" }
        return "porten er open, men ingen svar"
    } catch { return "feil: $($_.Exception.Message)" } finally { $c.Close() }
}

function Skriv([string]$Tekst, [string]$Farge = "Gray") { Write-Host $Tekst -ForegroundColor $Farge }

Skriv "`nSNOWMAN Base – portsjekk  ($(Get-Date -Format 'dd.MM.yyyy HH:mm'))" "Cyan"

# 1. Kvar peikar namnet, og kva er den offentlege adressa vi står bak no?
$namnIp = $null
try { $namnIp = ([System.Net.Dns]::GetHostAddresses($Namn) | Where-Object { $_.AddressFamily -eq "InterNetwork" } | Select-Object -First 1).IPAddressToString } catch {}
$minIp = $null
try { $minIp = (Invoke-RestMethod -Uri "https://api.ipify.org" -TimeoutSec 5).ToString().Trim() } catch {}

Skriv ("  {0,-34} {1}" -f "$Namn peikar på:", $(if ($namnIp) { $namnIp } else { "(fann ikkje namnet)" }))
Skriv ("  {0,-34} {1}" -f "Denne PC-en sin offentlege adresse:", $(if ($minIp) { $minIp } else { "(ukjend)" }))
$sameNett = $namnIp -and $minIp -and ($namnIp -eq $minIp)
if ($sameNett) {
    Skriv "`n  ! Du er på same nett som basen. Testen utanfrå er då ikkje til å stole på." "Yellow"
    Skriv "    Kople PC-en til mobilen (Wi-Fi av på PC-en, delt mobilnett) og køyr skriptet på nytt." "Yellow"
}

# 2. Lokalt (same nett som Pi-en)
Skriv "`nLokalt – $Lokal" "Cyan"
foreach ($p in $portar) {
    $open = Test-Port $Lokal $p.Port $Ventetid
    Skriv ("  {0,-5} {1,-24} {2}" -f $p.Port, $p.Kva, $(if ($open) { "open" } else { "stengd / svarar ikkje" })) $(if ($open) { "Green" } else { "DarkGray" })
}

# 3. Utanfrå (via det faste namnet)
if ($namnIp) {
    Skriv "`nUtanfrå – $Namn ($namnIp)" "Cyan"
    $feil = 0
    foreach ($p in $portar) {
        $open = Test-Port $namnIp $p.Port $Ventetid
        $status = if ($open) { "open" } else { "stengd" }
        $rett = ($status -eq $p.Ute)
        if (-not $rett) { $feil++ }
        $merk = if ($rett) { "OK" } elseif ($p.Ute -eq "stengd") { "FARE – skal vere stengd utanfrå! Fjern vidaresendinga i ruteren" } else { "skal vere open – send TCP $($p.Port) vidare til $Lokal i ruteren" }
        Skriv ("  {0,-5} {1,-24} {2,-7} {3}" -f $p.Port, $p.Kva, $status, $merk) $(if ($rett) { "Green" } elseif ($p.Ute -eq "stengd") { "Red" } else { "Yellow" })
    }
    if (Test-Port $namnIp 2101 $Ventetid) {
        Skriv ("`n  NTRIP-sjekk: " + (Test-Ntrip $namnIp 2101 $Mountpoint)) "Green"
    }
    if ($sameNett) { Skriv "`n  (Resultata utanfrå over kan vere feil fordi du er på same nett – sjå åtvaringa øvst.)" "Yellow" }
    elseif ($feil -eq 0) { Skriv "`n  Alt er som det skal: berre 2101 er open utanfrå." "Green" }
}
Skriv ""
