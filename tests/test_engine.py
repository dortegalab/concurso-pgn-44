import tempfile
import unittest
from pathlib import Path
import engine as e

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/"test.sqlite3"
        e.init_db(self.path)
        self.bank = e.bank(self.path)
    def tearDown(self):
        self.tmp.cleanup()
    def test_seed(self):
        self.assertEqual(len(self.bank),300)
        self.assertEqual(len(e.parse_csv(e.csv_bytes(self.bank))),300)
        e.init_db(self.path)
        self.assertEqual(len(e.bank(self.path)),300)
    def test_editorial(self):
        self.assertEqual(len({q["pregunta"] for q in self.bank}),300)
        self.assertEqual(len({q["tema"] for q in self.bank}),10)
        for q in self.bank:
            for letter in "ABCD":
                self.assertEqual(q["explicacion"].count("**"+letter+" · "),1)
            self.assertIn("**"+q["correcta"]+" · Correcta**",q["explicacion"])
            self.assertEqual(q["explicacion"].count("· Correcta**"),1)
    def test_personal(self):
        import ast, json, uuid
        tree=ast.parse(Path("app.py").read_text())
        tree.body=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in ("result_row","validate_progress")]
        env=dict(lookup={q["id"]:q for q in self.bank},json=json,uuid=uuid)
        exec(compile(tree,"session","exec"),env)
        run=dict(mode="Simulacro",reason="Finalizado",finished=1200,duration=240,answers=[[q["id"],q["correcta"]] for q in self.bank])
        raw=json.dumps(dict(format="PGN44-personal-1",runs=[run])).encode()
        restored=env["validate_progress"](raw)
        self.assertEqual(env["result_row"](restored[0])["correct"],300)
        for bad in [b'{}',b'{"version":1}',raw.replace(b'PGN44-',b'INVALID-')]:
            with self.assertRaises((KeyError,ValueError)):env["validate_progress"](bad)
    def test_score_and_timeout(self):
        q = e.new_quiz(self.bank[:3], "Simulacro", 1, now=100)
        q["answers"][self.bank[0]["id"]]=self.bank[0]["correcta"]
        q["answers"][self.bank[1]["id"]] = next(l for l in e.LETTERS if l!=self.bank[1]["correcta"])
        result=e.finish(q,"Tiempo agotado",self.path,now=200)
        self.assertEqual(result["correct"],1)
        self.assertEqual(result["answered"],2)
        self.assertEqual(result["score"],33.3)
        self.assertEqual(result["duration"],60)
        e.finish(q,"Tiempo agotado",self.path,now=201)
        self.assertEqual(len(e.history(self.path)),1)
    def test_adaptive(self):
        q=e.new_quiz(self.bank[:2],"Práctica adaptativa",0)
        q["answers"][self.bank[0]["id"]]=self.bank[0]["correcta"]
        e.finish(q,"Finalizado",self.path)
        records=e.history(self.path)
        self.assertEqual(e.choose(self.bank,1,"Repasar errores",records)[0]["id"],self.bank[1]["id"])
        self.assertEqual(e.choose(self.bank,1,"Práctica adaptativa",records)[0]["id"],self.bank[1]["id"])
    def test_import_duplicate_atomic(self):
        q=dict(self.bank[0]); q["id"]="NEW-1"
        e.import_questions([q],self.path)
        with self.assertRaises(ValueError): e.import_questions([q],self.path)
        self.assertEqual(len(e.bank(self.path)),301)
    def test_backup(self):
        q=e.new_quiz(self.bank[:2],"Simulacro",0)
        e.finish(q,"Finalizado",self.path)
        backup=e.validate_backup(e.export_backup(self.path))
        second=Path(self.tmp.name)/"second.sqlite3"
        e.init_db(second)
        e.restore_backup(backup,second)
        self.assertEqual(len(e.history(second)),1)
        self.assertEqual(e.bank(second),self.bank)
        e.archive_demo(second)
        self.assertEqual(len(e.bank(second)),300)
        self.assertEqual(len(e.history(second)),1)

if __name__ == "__main__": unittest.main()
