# Сборка экспликаций: build_city.py baker [needles ...] -> docs/art/<OUT>.docx
# Python с python-docx: /home/duch/.local/share/art_brief_venv/bin/python
import importlib, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "cities")]
from kit import Doc
ART = os.path.normpath(os.path.join(HERE, "../../docs/art")) + "/"
for name in sys.argv[1:]:
    m = importlib.import_module(name)
    D = Doc(); m.build(D); D.save(ART + m.OUT)
    subprocess.run(["zip", "-qd", ART + m.OUT, "*/"], stderr=subprocess.DEVNULL)
    print(ART + m.OUT)
