import unittest,json,ast,uuid
from pathlib import Path
from streamlit.testing.v1 import AppTest
import engine as e

class Routes(unittest.TestCase):
    def test_inventory(self):
        rows=e.parse_csv(Path('data/banco44.csv').read_bytes())+e.parse_csv(Path('data/casos.csv').read_bytes())
        self.assertEqual(len(set(q['id'] for q in rows)),650)
        self.assertEqual(len(set(q['pregunta'] for q in rows)),650)
        self.assertEqual(set(json.loads(Path('data/lecciones.json').read_text())),{q["tema"] for q in rows})
        common=set(json.loads(Path('data/comunes.json').read_text()))
        self.assertEqual(len(common),150)
        self.assertTrue(common<={q['id'] for q in rows[:300]})
    def test_routes(self):
        a=AppTest.from_file(str(Path("app.py").resolve()),default_timeout=15).run()
        def button(name):
            return next(b for b in a.button if name in b.label)
        def page(name):
            a.radio(key='page').set_value(name).run()
            assert not a.exception
        button("Iniciar diagnóstico").click().run()
        self.assertTrue(button('Cambiar').disabled)
        button("Finalizar ejercicio").click().run()
        button("Cambiar a 142").click().run()
        self.assertFalse(a.exception)
        self.assertEqual(a.metric[0].value,'451')
        self.assertEqual(len(a.session_state['runs']),0)
        page("Formación")
        a.radio(key="part_142").set_value("12 temas de aplicación").run()
        self.assertEqual(len(a.selectbox[0].options),12)
        a.selectbox[0].select('Restitución de tierras y víctimas').run()
        button("Resolver el caso").click().run()
        self.assertEqual(len(a.session_state['quiz']['questions']),5)
        button("Finalizar ejercicio").click().run()
        for name in ['Guía y fuentes','Mi progreso','Banco de preguntas','Respaldos','Inicio']:
            page(name)
        button("Cambiar a 44").click().run()
        self.assertEqual(a.session_state['runs'][0]['mode'],'Diagnóstico')
        page('Formación')
        a.radio(key='part_'+a.session_state['track']).set_value('12 temas de aplicación').run()
        self.assertEqual(len(a.selectbox[0].options),12)
        button('Practicar el módulo').click().run()
        self.assertEqual(len(a.session_state['quiz']['questions']),5)
        button('Finalizar ejercicio').click().run()
        button('Cambiar a 142').click().run()
        self.assertEqual(len(a.session_state['runs']),1)
        self.assertEqual(len(a.session_state['runs'][0]['answers']),5)
    def test_wrong_track(self):
        tree=ast.parse(Path('app.py').read_text())
        tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='validate_progress']
        env=dict(lookup={'shared':1},json=json,uuid=uuid)
        exec(compile(tree,'backup','exec'),env)
        raw=json.dumps(dict(format='PGN44-personal-1',runs=[])).encode()
        with self.assertRaises(ValueError):env['validate_progress'](raw,'PGN142-personal-1')
