"""A Streamlit smoke test in a copy, so it won't overwrite personal progress."""
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class InterfaceTests(unittest.TestCase):
    def test_practice_and_history(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(__file__).resolve().parents[1]
            # AppTest uses the imported engine module; run in separate process
            # for storage isolation.
            for name in ["app.py","engine.py","Guia_44.md","Guia_142.md"]:
                shutil.copy(root/name, Path(path)/name)
            shutil.copytree(root/"data", Path(path)/"data", ignore=shutil.ignore_patterns("*.sqlite*"))
            shutil.copy(root/"data"/"banco44.csv", Path(path)/"data"/"banco44.csv")
            code = '''
from streamlit.testing.v1 import AppTest
a=AppTest.from_file("app.py",default_timeout=15).run()
assert not a.exception, a.exception
a.radio(key="page").set_value("Practicar").run()
assert not a.exception, a.exception
next(b for b in a.button if b.label=="Iniciar ejercicio").click().run()
assert not a.exception, a.exception
next(r for r in a.radio if r.key.startswith("answer_")).set_value("A").run()
next(b for b in a.button if b.label=="Siguiente →").click().run()
next(r for r in a.radio if r.key.startswith("answer_")).set_value("B").run()
next(b for b in a.button if b.label=="Anterior" or b.label=="← Anterior").click().run()
assert next(r for r in a.radio if r.key.startswith("answer_")).value == "A"
next(b for b in a.button if b.label=="Finalizar ejercicio").click().run()
assert not a.exception, a.exception
assert any(m.value=="2/10" and m.label=="Respondidas" for m in a.metric)
for page in ("Mi progreso", "Banco de preguntas", "Respaldos", "Guía y fuentes", "Inicio"):
    a.radio(key="page").set_value(page).run()
    assert not a.exception, a.exception
other=AppTest.from_file("app.py", default_timeout=15).run()
assert not other.session_state["runs"] and len(a.session_state["runs"])==1
assert other.metric[0].value=="452"
other.radio(key="page").set_value("Banco de preguntas").run()
assert not other.get("file_uploader")
next(b for b in a.button if "Iniciar diagnóstico" in b.label).click().run()
from collections import Counter
assert list(Counter(q["tema"] for q in a.session_state["quiz"]["questions"]).values()) == [2]*12
next(b for b in a.button if b.label=="Finalizar ejercicio").click().run()
assert not a.exception and len(a.dataframe)==1
next(b for b in a.button if b.label=="Preparar otro ejercicio").click().run()
a.segmented_control[0].set_value("Práctica adaptativa").run()
next(b for b in a.button if b.label=="Iniciar ejercicio").click().run()
next(r for r in a.radio if r.key.startswith("answer_")).set_value("C").run()
assert not a.exception and len(a.success)+len(a.error)==1
next(b for b in a.button if b.label=="Siguiente →").click().run()
next(b for b in a.button if b.label=="← Anterior").click().run()
r=next(r for r in a.radio if r.key.startswith("answer_"))
assert r.disabled and r.value=="C", (r.disabled,r.value)

'''
            import subprocess, sys
            clean_env = dict(os.environ)
            clean_env.pop("APP_PASSWORD", None)
            run = subprocess.run([sys.executable, "-c", code], cwd=path, env=clean_env,
                                 capture_output=True, text=True, timeout=60)
            self.assertEqual(run.returncode, 0, msg=run.stdout+run.stderr)
