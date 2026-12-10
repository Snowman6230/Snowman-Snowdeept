"""v1.6.217: tidlegare spor (Flate) skal ikkje halde att lesinga av mottakaren. Sjekkar «Siste trakking» med
tidsrom (fra/til), mellomlageret i area() og at FRAMFOR (ahead) og area() ikkje held låsen på snøflateminnet lenge.
Køyr: python3 test/testflatelast.py"""
import sys, tempfile, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import snoflate as SF

feil = 0
def sjekk(namn, ok, info=""):
    global feil
    print(("OK  " if ok else "FEIL") + " " + namn + (": " + info if info else "")); feil += not ok

S = SF.SnowSurface(Path(tempfile.mkdtemp()) / "sf.json")
ter = lambda la, lo: {"h": 800.0}
now = time.time(); H = 3600; D = 86400
E0, N0 = 375000, 6920000
def spor(y, t0, t1, n=200, s=800.9):
    for x in range(n):
        for w in range(-2, 3):
            la, lo = SF.utm_inverse(E0 + x + 0.5, N0 + y + w + 0.5, 32)
            S.add(la, lo, s, ter, t=now + t0 + (t1 - t0) * x / n)
spor(0, -2 * D - 2 * H, -2 * D)        # siste trakking for 2 døgn sidan
spor(100, -0.5 * H, 0)                 # økta som går no, eige spor
spor(0, -0.4 * H, -0.3 * H, n=50)      # økta no køyrer òg over ein del av den siste trakkinga (50 m)
la0, lo0 = SF.utm_inverse(E0 - 20, N0 - 20, 32); la1, lo1 = SF.utm_inverse(E0 + 220, N0 + 140, 32)
si = S.summary([72], before=now - 0.6 * H)["sist"]
alle = S.area(la0, lo0, la1, lo1, max_age_h=72)
sist = S.area(la0, lo0, la1, lo1, max_age_h=72, fra=si["start"], til=si["slutt"])
n_alle, n_sist = len(alle["cells"]), len(sist["cells"])
sjekk("utan tidsrom: siste trakking + økta no", n_alle >= 1900, str(n_alle))
sjekk("med tidsrom: berre den siste trakkinga (200 × 5 ruter)", 900 <= n_sist <= 1000, str(n_sist))
nye = [c for c in sist["cells"] if c[3] < 1]
sjekk("ingen ruter frå økta no i «Siste trakking»", not nye, f"{len(nye)} nye")
# rutene som vart køyrde på nytt no, er med med den førre målinga (frå trakkinga for 2 døgn sidan)
gl = [c for c in sist["cells"] if SF.utm_forward(c[0], c[1], 32)[0] < E0 + 50]
sjekk("køyrd på nytt no: med frå førre måling", len(gl) >= 200 and min(c[3] for c in gl) > 40, f"{len(gl)} ruter, alder {min(c[3] for c in gl) if gl else '-'} t")

# mellomlager: same utsnitt same minutt = same svar utan ny utrekning
t = time.perf_counter(); a = S.area(la0, lo0, la1, lo1, max_age_h=72); t1 = time.perf_counter() - t
sjekk("mellomlager gir same svar", a is alle)
sjekk("mellomlager er raskt", t1 < 0.005, f"{t1*1000:.2f} ms")
S.AREA_TTL = 0
sjekk("utan mellomlager blir det rekna på nytt", S.area(la0, lo0, la1, lo1, max_age_h=72) is not alle)
S.AREA_TTL = 60.0

# låsen: ein tråd som tek låsen kvar 2. ms (som lesinga av mottakaren) skal ikkje vente lenge medan area/ahead reknar
for y in range(200, 600, 2):
    spor(y, -5 * H, -4 * H, n=200)   # ca. 100 000 ruter til
S.AREA_TTL = 0
vent = []; stopp = False
def lesar():
    while not stopp:
        t = time.perf_counter()
        with S.lock: pass
        vent.append(time.perf_counter() - t); time.sleep(0.002)
th = threading.Thread(target=lesar); th.start()
la2, lo2 = SF.utm_inverse(E0 + 230, N0 + 620, 32)
t = time.perf_counter(); r = S.area(la0, lo0, la2, lo2, max_age_h=72); ta = time.perf_counter() - t
la3, lo3 = SF.utm_inverse(E0 + 100, N0 + 300, 32)
t = time.perf_counter(); S.ahead(la3, lo3, 90.0, 6.6, ter, max_age_h=72); tf = time.perf_counter() - t
stopp = True; th.join()
mx = max(vent) * 1000
sjekk("area og ahead held låsen kort (lesinga ventar under 60 ms)", mx < 60, f"maks {mx:.0f} ms · area {ta*1000:.0f} ms, ahead {tf*1000:.0f} ms, {len(r['cells'])} ruter")
print("ALLE OK" if not feil else f"{feil} FEIL"); sys.exit(1 if feil else 0)
