"""v1.6.193: innstillingane skal tole straumbrot – øydelagd fil blir erstatta av reservekopien, aldri av standardverdiar."""
import json, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import snowman_pc as S

d = Path(tempfile.mkdtemp())
S.CFG_FILE = d / "snowman-config.local.json"
S.CFG["antZ"] = 1.9; S.CFG["zOff"] = 0.123; S.CFG["calibrated"] = True; S.CFG["serial_port"] = "COM3"
S.save_cfg()
S.CFG["zOff"] = 0.125; S.save_cfg()           # andre lagring: reservekopien er no den første
assert (d / "snowman-config.local.json.bak").exists(), "manglar reservekopi"
assert json.loads((d / "snowman-config.local.json.bak").read_text())["zOff"] == 0.123
# straumbrot: fila blir null-byte / halv
(d / "snowman-config.local.json").write_bytes(b"\x00" * 40)
S.CFG.update(antZ=2.8, zOff=0.0, calibrated=False, serial_port="")
S.CFG_NOTE.clear(); S.load_cfg()
assert S.CFG["calibrated"] is True and S.CFG["zOff"] == 0.123 and S.CFG["serial_port"] == "COM3", S.CFG
assert any("reservekopien" in m for m in S.CFG_NOTE), S.CFG_NOTE
assert list(d.glob("*.oydelagd-*")), "den øydelagde fila skal takast vare på"
assert json.loads((d / "snowman-config.local.json").read_text())["zOff"] == 0.123, "god utgåve skal setjast på plass att"
# ei øydelagd fil skal aldri overskrive reservekopien
(d / "snowman-config.local.json").write_text("{halv")
S.CFG["zOff"] = 0.2; S.save_cfg()
assert json.loads((d / "snowman-config.local.json.bak").read_text())["zOff"] == 0.123
print("OK – innstillingane tolar straumbrot (reservekopi, gjenoppretting, ingen standardverdiar)")
