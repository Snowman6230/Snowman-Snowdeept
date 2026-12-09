# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Testar for GEO-kalibreringa.

Testdata: test/data/test-*.rtcm3 er RTKLIB sine testdata (stasjon 0759 og 3040, 3,3 km, 2005, © T. Takasu, BSD-2),
koda om til RTCM 3 (1006, 1019, 1074) med test/lag_testdata.py og flytte 1024 veker fram, så GPS-veka blir rett
tolka i dag. Fasit er rnx2rtkp (RTKLIB-EX 2.5.1) med same innstillingar på dei originale RINEX-filene:
35.160875024 139.613838566 70.2793 (Q=1 i 115 av 115 epokar).

Køyr:  cd geokalibrering/v1.0 && python -m unittest discover -s test -v
"""
import json
import math
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HER = Path(__file__).resolve().parent
sys.path.insert(0, str(HER.parent))
import geokjerne as G  # noqa: E402

FASIT = (35.160875024, 139.613838566, 70.2793)


def lag_zip(mappe, med_info=True):
    z = Path(mappe) / "SNOWMAN-Base-radata-FJELL-test.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.write(HER / "data" / "test-rover-0759.rtcm3", "radata/20241116/mottakar_20241116_00.raw")
        f.write(HER / "data" / "test-ref-3040.rtcm3", "radata/20241116/rele-TH_20241116_00.raw")
        if med_info:
            f.writestr("info.json", json.dumps({"program": "SNOWMAN Base", "versjon": "1.5.3", "mountpoint": "FJELL",
                "kjelder": [{"namn": "mottakar", "type": "seriell", "aktiv": True,
                             "base": {"station": 980, "lat": 35.16, "lon": 139.61, "h": 70.0}},
                            {"namn": "rele-TH", "type": "ntrip", "aktiv": False}]}))
    return z


class TestKoordinatar(unittest.TestCase):
    def test_ecef_rundtur(self):
        p = (62.396060590, 6.598998035, 82.470)
        q = G.ecef_til_geo(*G.geo_til_ecef(*p))
        self.assertAlmostEqual(q[0], p[0], places=10)
        self.assertAlmostEqual(q[1], p[1], places=10)
        self.assertAlmostEqual(q[2], p[2], places=4)

    def test_utm32(self):
        # Stativpunktet til Norman 7.12.2026: Trimble gav N 6908950,571 Aust 378013,788 (UTM32) – rekna attende hit
        n, e = G.utm(62.30547, 6.63, 32)
        self.assertTrue(6.9e6 < n < 6.92e6 and 3.7e5 < e < 3.9e5)
        n0, e0 = G.utm(0.0, 9.0, 32)          # sentralmeridianen på ekvator
        self.assertAlmostEqual(n0, 0.0, places=3)
        self.assertAlmostEqual(e0, 500000.0, places=3)

    def test_nn2000(self):
        # Basen i Dalevegen: h 82,470 → NN2000 37,722 m (Trimble norway18b og SNOWMAN Base 1.5.2)
        N = G.geoide.n(62.396060590, 6.598998035)
        self.assertAlmostEqual(82.470 - N, 37.722, delta=0.002)


class TestZip(unittest.TestCase):
    def test_les_og_foreslaa(self):
        with tempfile.TemporaryDirectory() as d:
            data = G.les_zip(lag_zip(d))
            self.assertEqual([k["namn"] for k in data["kjelder"]], ["mottakar", "rele-TH"])
            self.assertEqual(G.foreslaa(data["kjelder"]), ("mottakar", "rele-TH"))

    def test_utan_info(self):
        with tempfile.TemporaryDirectory() as d:
            data = G.les_zip(lag_zip(d, med_info=False))
            rover, ref = G.foreslaa(data["kjelder"])
            self.assertTrue(rover and ref and rover != ref)


class TestUtrekning(unittest.TestCase):
    def test_same_svar_som_rnx2rtkp(self):
        with tempfile.TemporaryDirectory() as d:
            r = G.rekn(lag_zip(d), utmappe=d)
            p = r["punkt"]
            dn, de, du = G.enu(FASIT, (p["lat"], p["lon"], p["h"]))
            self.assertLess(math.hypot(dn, de), 0.003, f"plan {dn:.4f} {de:.4f}")
            self.assertLess(abs(du), 0.005, f"høgd {du:.4f}")
            self.assertGreaterEqual(r["fix"], 95)
            self.assertAlmostEqual(r["baseline_km"], 3.3, delta=0.2)
            self.assertIn("MODE BASE 980 35.16087", r["kommandoar"][1])
            self.assertEqual(r["kommandoar"][0], "CONFIG UNDULATION 0.0")
            for f in ("rapport.html", "rapport.txt", "resultat.json"):
                self.assertTrue((Path(r["mappe"]) / f).exists(), f)
            self.assertFalse(list(Path(r["mappe"]).glob("*.rtcm3")))

    def test_handskriven_referanse(self):
        with tempfile.TemporaryDirectory() as d:
            z = lag_zip(d)
            r0 = G.rekn(z, utmappe=d)
            rp = r0["ref_pos"]
            # Flytt referansen 10 cm nord: svaret skal flytte seg like mykje
            dlat = 0.10 / 111000
            r1 = G.rekn(z, refpos=(rp["lat"] + dlat, rp["lon"], rp["h"]), utmappe=d)
            dn, de, du = G.enu((r0["punkt"]["lat"], r0["punkt"]["lon"], r0["punkt"]["h"]),
                               (r1["punkt"]["lat"], r1["punkt"]["lon"], r1["punkt"]["h"]))
            self.assertAlmostEqual(dn, 0.10, delta=0.01)
            self.assertEqual(r1["ref_pos"]["kjelde"], "hand")

    def test_ei_kjelde_gir_feil(self):
        with tempfile.TemporaryDirectory() as d:
            z = Path(d) / "ein.zip"
            with zipfile.ZipFile(z, "w") as f:
                f.write(HER / "data" / "test-rover-0759.rtcm3", "radata/20241116/mottakar_20241116_00.raw")
            with self.assertRaises(RuntimeError):
                G.rekn(z, utmappe=d)


if __name__ == "__main__":
    unittest.main()
