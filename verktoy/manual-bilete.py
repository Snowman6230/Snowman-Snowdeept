#!/usr/bin/env python3
# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Tek skjermbileta til brukarmanualane (docs/brukarmanual/bilete/) på nytt.

Køyr ALDRI mot ei maskin i drift – berre mot ein testkopi med simulert mottakar (bileta skal vise TEST/SIMULERT).

Førebuing (Linux, testkopi av repoet, t.d. git worktree i /tmp/man):
  pc/v1.6:     python simuler-leica.py data/sim-port.txt --anlegg --helling --ins &
               python snowman_pc.py --http-port 8798 --serial $(cat data/sim-port.txt) --simulert --lan &
               (eit terrenglag i data/terrain og lagra kalibrering – antenne 2,8 m)
  base/v1.0:   python snowman_base.py --data /tmp/basedata mountpoint ny FJELL --tcp-tenar 5016
               python snowman_base.py --data /tmp/basedata start &   + ein RTCM-simulator inn på port 5016
  kontor/v1.0: python snowman_kontor.py --data /tmp/offdata start &
  geokalibrering/v1.0: python geo_kalibrering.py --ikkje-opne &   (testfila blir laga av test/test_geo.py:lag_zip)
  Lag demobrukarar (aldri ekte passord):  admin / demo-admin-1 (administrator), maskin / demo-maskin-1 (maskin)
  i Base og Office, og kople Snowdeep (8798) til Office (127.0.0.1:8790, maskin).

Bruk:  python verktoy/manual-bilete.py [snowdeep] [base] [office] [geo]     (standard: alle)
Etterpå: python verktoy/lag-manualar.py, og last opp til Google Disk (sjå docs/brukarmanual/LES-MEG.md).
"""
import asyncio, os
import sys
from pathlib import Path

from playwright.async_api import async_playwright

UT = Path(__file__).resolve().parent.parent / "docs" / "brukarmanual" / "bilete"
SD, BA, OF, KART = "http://localhost:8798/", "http://localhost:8780/", "http://localhost:8790/", "http://localhost:8770/"
SD = os.environ.get("MANUAL_SD", SD)   # v1.6.219: anna Snowdeep (t.d. med fargelag og simulator over anlegget)
ADMIN, ADMIN_PW = "admin", "demo-admin-1"
INNST = [("machine", "sd10_innst_maskin"), ("snow", "sd11_innst_snodjupne"), ("target", "sd12_innst_maldjupne"),
         ("map", "sd13_innst_kart_gnss"), ("cal", "sd14_innst_antenne"), ("terrain", "sd15_innst_terreng"),
         ("ctl", "sd16_innst_kontroll"), ("trase", "sd17_innst_trasear"), ("fuel", "sd18_innst_drivstoff"),
         ("report", "sd19_innst_rapport"), ("history", "sd20_innst_historikk"), ("sys", "sd21_innst_system")]


async def lagre(pg, namn, element=None):
    sti = UT / (namn + ".png")
    if element:
        await pg.locator(element).screenshot(path=str(sti))
    else:
        await pg.screenshot(path=str(sti))
    # manualane brukar jpg for skjermbilete (mindre filer)
    from PIL import Image
    Image.open(sti).convert("RGB").save(UT / (namn + ".jpg"), quality=86, optimize=True)
    sti.unlink()


async def stort_innst(pg, h=980):
    await pg.evaluate(f"""(()=>{{let s=document.getElementById('settings');s.style.left='20px';s.style.top='10px';
        s.style.width='760px';s.style.height='{h}px';s.style.maxHeight='{h}px'}})()""")
    await pg.wait_for_timeout(400)


async def snowdeep(b):
    pg = await b.new_page(viewport={"width": 1280, "height": 800})
    E, W = pg.evaluate, pg.wait_for_timeout
    await pg.goto(SD); await W(7000)
    await E("NYV.set('ny')"); await E("toggleBigBtn(false)")
    await E("PROF.box('L',false)"); await E("PROF.box('T',false)"); await E("setView('kart')"); await W(1000)
    if "START" in await E("document.getElementById('nyPrepTxt').textContent"):
        await E("togglePreparing()")
    await W(20000)
    await lagre(pg, "sd01_hovudskjerm")
    await E("setView('3d')"); await W(6000); await lagre(pg, "sd02_3d")
    await E("setView('frontrute')"); await W(5000); await lagre(pg, "sd03_frontrute")
    await E("setView('kart')"); await W(1500)
    await E("NYV.meir(new MouseEvent('click'))"); await W(1200); await lagre(pg, "sd04_meir")
    await E("NYV.meir(new MouseEvent('click'))"); await W(800)
    await pg.click("#nySurf"); await W(1000); await lagre(pg, "sd05_flate")
    await pg.mouse.click(500, 300); await W(800)
    await E("PROF.box('L',true)"); await E("PROF.box('T',true)"); await W(2500); await lagre(pg, "sd06_profilboksar")
    await E("PROF.box('L',false)"); await E("PROF.box('T',false)"); await W(800)
    await E("openViewMenu(new MouseEvent('click'))"); await W(800); await lagre(pg, "sd07_visingsmeny")
    await pg.mouse.click(500, 300); await W(500)
    await E("NYV.set('klassisk')"); await W(2500); await lagre(pg, "sd08_klassisk"); await E("NYV.set('ny')"); await W(1500)
    await pg.close()
    pg = await b.new_page(viewport={"width": 1280, "height": 1000})
    E, W = pg.evaluate, pg.wait_for_timeout
    await pg.goto(SD); await W(6000); await E("toggleSettings()"); await W(1500); await stort_innst(pg)
    for fane, namn in INNST:
        await E(f"showTab('{fane}')"); await W(1200); await lagre(pg, namn, "#settings")
    await E("showTab('trase')"); await W(1500); await stort_innst(pg, 780)
    await lagre(pg, "sd22_innst_office_kopling", "#settings")
    await pg.close()
    pg = await b.new_page(viewport={"width": 1280, "height": 900})
    await pg.goto(SD + "ntrip"); await pg.wait_for_timeout(3000)
    await pg.evaluate("""(()=>{const v={serial_port:'COM3',baud:'115200',caster:'fjellsatra.duckdns.org',
        caster_port:'2101',mountpoint:'FJELL',username:'maskin'};for(const k in v){document.getElementById(k).value=v[k]}
        const s=document.getElementById('rtk_mode');for(const o of s.options){if(/UM981/.test(o.text))s.value=o.value}})()""")
    await pg.wait_for_timeout(500); await lagre(pg, "sd30_ntrip")   # eksempelverdiar, ikkje lagra
    await pg.set_viewport_size({"width": 1280, "height": 800})
    await pg.goto(SD + "hud"); await pg.wait_for_timeout(3000); await lagre(pg, "sd31_hud")
    await pg.goto(SD + "feilsok"); await pg.wait_for_timeout(4000); await lagre(pg, "sd32_feilsok")
    await pg.close()
    await oppdvarsel(b)


async def oppdvarsel(b):
    """Oppdateringsvarselet (1.6.216): eksempelversjon, ingenting blir henta."""
    pg = await b.new_page(viewport={"width": 1280, "height": 800})
    E, W = pg.evaluate, pg.wait_for_timeout
    await pg.goto(SD); await W(6000); await E("NYV.set('ny')"); await E("toggleBigBtn(false)")
    await E("PROF.box('L',false)"); await E("PROF.box('T',false)")
    if "STOPP" in await E("document.getElementById('nyPrepTxt').textContent"):
        await E("togglePreparing()")
    await W(1500)
    eks = """{ok:true,ny:true,versjon:'1.6.216',ny_versjon:'1.6.217',dato:'2026-12-12',kjelde:'github',
        nytt:['Døme: retta noko i kartet','Døme: ny knapp i Flate-valet'],viktig:%s}"""
    await E("OPPD._vis(" + eks % "false" + ")"); await W(1200)
    await E("NYV.meir(new MouseEvent('click'))"); await W(1200); await lagre(pg, "sd24_oppd_meir")
    await E("NYV.meir(new MouseEvent('click'))"); await W(600)
    await E("toggleSettings()"); await W(1500); await E("showTab('sys')"); await W(1200); await stort_innst(pg, 700)
    await lagre(pg, "sd25_oppd_system", "#settings")
    await E("toggleSettings()"); await W(800)
    await E("OPPD._vis(" + eks % "true" + ")"); await W(1500); await lagre(pg, "sd26_oppd_viktig")
    await pg.close()


async def terrengfargar(b):
    """v1.6.219: terrengfargar (dronefoto/ortofoto). Krev eit fargelag i Snowdeep-en på SD og simulator over området
    (simuler-leica.py --anlegg). Køyr: MANUAL_SD=http://localhost:8810/ python3 verktoy/manual-bilete.py fargar"""
    pg = await b.new_page(viewport={"width": 1440, "height": 900})
    E, W = pg.evaluate, pg.wait_for_timeout
    await pg.goto(SD); await W(9000)
    await E("NYV.set('ny')")
    for x in ("PROF.box('L',false)", "PROF.box('T',false)"):
        await E(x)
    if "STOPP" not in (await E("document.getElementById('nyPrepTxt').textContent")).upper():
        await E("togglePreparing()")
    await W(9000); await E("map.setZoom(18)"); await W(4000)
    await lagre(pg, "sd33_fargar_2d")
    await E("setView('3d')"); await W(12000)
    await lagre(pg, "sd34_fargar_3d")
    await E("setView('kart')"); await W(800)
    await E("toggleSettings()"); await W(1200); await E("showTab('terrain')"); await W(1500); await stort_innst(pg, 980)
    await E("""(() => { let h = document.getElementById('ortoList').previousElementSibling.previousElementSibling; h.scrollIntoView();
        let p = h.parentElement; while (p && p.scrollHeight <= p.clientHeight) p = p.parentElement; if (p) p.scrollTop -= 190; })()""")
    await W(600)
    await lagre(pg, "sd35_innst_fargar", "#settings")
    await pg.close()


async def logg_inn(pg, url):
    await pg.goto(url); await pg.wait_for_timeout(2500)
    inp = pg.locator("input:visible")
    await inp.nth(0).fill(ADMIN); await inp.nth(1).fill(ADMIN_PW)
    await pg.get_by_role("button", name="Logg inn").first.click(); await pg.wait_for_timeout(2500)


async def base(b):
    pg = await b.new_page(viewport={"width": 1280, "height": 800})
    await pg.goto(BA); await pg.wait_for_timeout(3500); await lagre(pg, "ba01_status")
    await logg_inn(pg, BA + "oppsett/")
    await lagre(pg, "ba03_oversikt")
    for fane, namn in [("Mountpoints", "ba04_mountpoints"), ("Tilgang", "ba06_tilgang"), ("Brukarar", "ba07_brukarar"),
                       ("System", "ba08_system")]:
        await pg.get_by_role("button", name=fane, exact=True).first.click(); await pg.wait_for_timeout(2500)
        # testmiljøet når ikkje internett: ikkje vis feilmeldinga om offentleg IP
        await pg.evaluate("""(()=>{const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
            while(n=w.nextNode()){if(/Tunnel connection|agent proxy|403 Forbidden/.test(n.nodeValue))
            n.nodeValue='(her står den offentlege IP-adressa til anlegget)'}})()""")
        await lagre(pg, namn)
    await pg.get_by_role("button", name="Mountpoints", exact=True).first.click(); await pg.wait_for_timeout(1500)
    await pg.get_by_role("button", name="+ Nytt mountpoint").click(); await pg.wait_for_timeout(1500)
    await lagre(pg, "ba05_nytt_mountpoint")
    await pg.close()


async def office(b):
    pg = await b.new_page(viewport={"width": 1280, "height": 800})
    await logg_inn(pg, OF)
    for fane, namn in [("System", "of08_system"), ("Oversikt", "of03_kontorside"), ("Anleggspakke", "of05_anleggspakke"),
                       ("Forslag", "of06_forslag"), ("Forbetringar", "of07_forbetringar"), ("Brukarar", "of04_brukarar")]:
        await pg.get_by_role("button", name=fane, exact=True).first.click(); await pg.wait_for_timeout(2500)
        await lagre(pg, namn)
    await pg.goto(KART); await pg.wait_for_timeout(8000); await lagre(pg, "of09_kart_og_anlegg")
    await pg.evaluate("toggleSettings()"); await pg.wait_for_timeout(1000)
    await pg.evaluate("showTab('kontor')"); await pg.wait_for_timeout(3000); await stort_innst(pg, 780)
    await lagre(pg, "of10_office_publiser", "#settings")
    await pg.close()


async def geo(b):
    import sys
    import tempfile
    sys.path.insert(0, str(UT.parent.parent.parent / "geokalibrering" / "v1.0" / "test"))
    import test_geo
    zp = test_geo.lag_zip(tempfile.mkdtemp())
    pg = await b.new_page(viewport={"width": 1280, "height": 900})
    await pg.goto("http://127.0.0.1:8785/"); await pg.wait_for_timeout(1000)
    await pg.set_input_files("#fil", str(zp)); await pg.wait_for_timeout(2000)
    await lagre(pg, "geo02_kjelder")
    await pg.click("#rekn")
    for _ in range(120):
        if await pg.is_visible("#s3"):
            break
        await pg.wait_for_timeout(500)
    await pg.wait_for_timeout(1500)
    sti = UT / "geo03_resultat.png"
    await pg.screenshot(path=str(sti), full_page=True)
    from PIL import Image
    Image.open(sti).convert("RGB").save(UT / "geo03_resultat.jpg", quality=86, optimize=True)
    sti.unlink()
    await pg.close()


async def main(kva):
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        if "snowdeep" in kva: await snowdeep(b)
        if "base" in kva: await base(b)
        if "office" in kva: await office(b)
        if "geo" in kva: await geo(b)
        if "fargar" in kva: await terrengfargar(b)
        await b.close()
    print("Bileta er lagra i", UT, "– sjå over dei før du lagar manualane.")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or ["snowdeep", "base", "office", "geo"]))
