import json,unittest,csv
from pathlib import Path
from streamlit.testing.v1 import AppTest
import engine as e
root=Path(__file__).resolve().parents[1]
class VersionFive(unittest.TestCase):
    def test_new_bank(self):
        rows=e.parse_csv((root/'data/nuevas.csv').read_bytes())
        groups=json.loads((root/'data/formacion.json').read_text())
        self.assertEqual(len(rows),58)
        self.assertEqual(len(groups),15)
        for topic in groups:
            self.assertEqual(sum(r["tema"]==topic for r in rows),3)
        allq=rows+sum([e.parse_csv((root/f'data/{file}.csv').read_bytes()) for file in ['banco44','casos']],[])
        self.assertEqual(len({q["id"] for q in allq}),708)
        self.assertEqual(len({q["pregunta"] for q in allq}),708)
        with (root/'data/revision.csv').open(encoding="utf-8-sig") as f:
            reviews=list(csv.DictReader(f))
        self.assertEqual({r["ID"] for r in reviews},{q["id"] for q in allq[58:]})
        self.assertEqual(sum(r['Control']=='Resultado recalculado' for r in reviews),142)
    def test_diversity(self):
        q=e.parse_csv((root/'data/banco44.csv').read_bytes())
        sample=e.choose(q,30,"Simulacro",[],seed=15)
        self.assertEqual(len({tuple(sorted(x['opcion_'+l] for l in 'abcd')) for x in sample}),30)
    def test_formacion(self):
        a=AppTest.from_file(str(root/'app.py'),default_timeout=15).run()
        def click(label):
            next(b for b in a.button if label in b.label).click().run()
            assert not a.exception
        def page(label):
            a.radio(key="page").set_value(label).run()
            assert not a.exception
        click("Explorar los 15")
        self.assertEqual(len(a.session_state['quiz']['questions']),15)
        click("Finalizar ejercicio")
        for k,m in [('44',7),('142',6)]:
            if k=='142':
                click('Cambiar a 142')
            page('Formación')
            self.assertEqual(len(a.selectbox[0].options),15)
            a.selectbox[0].select('Ofimática y análisis de tablas').run()
            click('Evaluación al final')
            self.assertEqual(len(a.session_state['quiz']['questions']),3)
            click("Finalizar ejercicio")
            page("Comportamentales")
            click('Resolver situaciones')
            self.assertEqual(len(a.session_state['quiz']['questions']),m)
            click('Finalizar ejercicio')
            page("Mi progreso")
            page('Respaldos')
            page('Guía y fuentes')
            self.assertGreaterEqual(len(a.get("download_button")),3)
