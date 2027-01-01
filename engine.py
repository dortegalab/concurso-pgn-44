"""Banco y motor de simulacros, independientes de la interfaz."""
from __future__ import annotations
import csv
import io
import json
import random
import sqlite3
import time
import uuid
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

FIELDS = ("id", "tema", "subtema", "dificultad", "pregunta", "opcion_a",
          "opcion_b", "opcion_c", "opcion_d", "correcta", "explicacion", "fuente")
LETTERS = "ABCD"
LEVELS = ("Básica", "Intermedia", "Avanzada")
DB = Path(__file__).parent / "data" / "progreso.sqlite3"


@contextmanager
def connection(path: Path = DB):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(path: Path = DB):
    with connection(path) as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS questions (
            id TEXT PRIMARY KEY, tema TEXT NOT NULL, subtema TEXT NOT NULL,
            dificultad TEXT NOT NULL, pregunta TEXT NOT NULL,
            opcion_a TEXT NOT NULL, opcion_b TEXT NOT NULL, opcion_c TEXT NOT NULL,
            opcion_d TEXT NOT NULL, correcta TEXT NOT NULL CHECK(correcta IN ('A','B','C','D')),
            explicacion TEXT NOT NULL, fuente TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS attempts (
            id TEXT PRIMARY KEY, started REAL NOT NULL, finished REAL NOT NULL,
            mode TEXT NOT NULL, duration INTEGER NOT NULL, reason TEXT NOT NULL,
            items_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        if not c.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
            seed = Path(__file__).parent / "data" / "banco44.csv"
            rows = parse_csv(seed.read_bytes())
            _insert(c, rows)
            c.execute("INSERT INTO settings VALUES ('seeded','1')")


def parse_csv(raw: bytes) -> list[dict]:
    try:
        data = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("El archivo necesita codificación UTF-8.") from exc
    try:
        dialect = csv.Sniffer().sniff(data[:8192], delimiters=",;\t")
        reader = csv.DictReader(io.StringIO(data), dialect=dialect)
    except csv.Error as exc:
        raise ValueError("No se reconoció un CSV con encabezados.") from exc
    if reader.fieldnames is None or set(reader.fieldnames) != set(FIELDS):
        raise ValueError("Encabezados esperados: " + ", ".join(FIELDS))
    seen, rows = set(), []
    for line, record in enumerate(reader, 2):
        if None in record or any(record.get(k) is None for k in FIELDS):
            raise ValueError(f"Fila {line}: número incorrecto de columnas.")
        q = {k: record[k].strip() for k in FIELDS}
        if not all(q.values()):
            raise ValueError(f"Fila {line}: todos los campos son obligatorios.")
        if q["correcta"].upper() not in LETTERS or len(q["correcta"]) != 1:
            raise ValueError(f"Fila {line}: correcta debe ser A, B, C o D.")
        q["correcta"] = q["correcta"].upper()
        if q["dificultad"] not in LEVELS:
            raise ValueError(f"Fila {line}: dificultad debe ser Básica, Intermedia o Avanzada.")
        if len({q[f"opcion_{l.lower()}"].casefold() for l in LETTERS}) != 4:
            raise ValueError(f"Fila {line}: las cuatro opciones deben ser distintas.")
        if q["id"] in seen:
            raise ValueError(f"Fila {line}: ID repetido ({q['id']}).")
        seen.add(q["id"]); rows.append(q)
    if not rows:
        raise ValueError("El archivo no contiene preguntas.")
    return rows


def csv_bytes(rows: list[dict], fields=FIELDS) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def _insert(c, rows):
    names = ",".join(FIELDS)
    placeholders = ",".join("?" for _ in FIELDS)
    c.executemany(f"INSERT INTO questions ({names}) VALUES ({placeholders})",
                  [[q[k] for k in FIELDS] for q in rows])


def import_questions(rows, path: Path = DB):
    with connection(path) as c:
        ids = {r["id"] for r in c.execute("SELECT id FROM questions")}
        dup = ids & {q["id"] for q in rows}
        if dup:
            raise ValueError("Ya existen estos ID: " + ", ".join(sorted(dup)[:12]) +
                             ". Usa ID nuevos; no se reemplazaron preguntas.")
        _insert(c, rows)
    return len(rows)


def bank(path: Path = DB, include_archived=False):
    with connection(path) as c:
        where = "" if include_archived else " WHERE active=1"
        return [dict(r) for r in c.execute("SELECT * FROM questions" + where + " ORDER BY tema,id")]


def archive_demo(path: Path = DB):
    with connection(path) as c:
        c.execute("UPDATE questions SET active=0 WHERE fuente LIKE 'Demostración original:%'")


def history(path: Path = DB):
    with connection(path) as c:
        result = []
        for r in c.execute("SELECT * FROM attempts ORDER BY finished DESC"):
            item = dict(r)
            item["items"] = json.loads(item.pop("items_json"))
            item["total"] = len(item["items"])
            item["correct"] = sum(x["is_correct"] for x in item["items"])
            item["answered"] = sum(x["answer"] is not None for x in item["items"])
            item["score"] = round(100 * item["correct"] / item["total"], 1) if item["total"] else 0
            result.append(item)
        return result


def mastery(attempts):
    stats = defaultdict(lambda: {"total": 0, "correct": 0, "answered": 0, "latest_correct": None})
    # Chronological, so latest_correct reflects the most recent encounter.
    for attempt in reversed(attempts):
        for item in attempt["items"]:
            row = stats[item["question"]["id"]]
            row["total"] += 1
            row["correct"] += int(item["is_correct"])
            row["answered"] += int(item["answer"] is not None)
            row["latest_correct"] = item["is_correct"]
    return dict(stats)


def choose(questions, count, mode, attempts, seed=None):
    if count < 1 or count > len(questions):
        raise ValueError("Cantidad de preguntas fuera del rango disponible.")
    rng = random.Random(seed)
    pool = list(questions)
    rng.shuffle(pool)
    if mode == "Repasar errores":
        stats = mastery(attempts)
        pool = [q for q in pool if q["id"] in stats and not stats[q["id"]]["latest_correct"]]
        if len(pool) < count:
            raise ValueError("No hay suficientes preguntas pendientes de repaso.")
    elif mode == "Práctica adaptativa":
        stats = mastery(attempts)
        # Recent errors first, then unseen material, then items already answered correctly.
        def key(q):
            s = stats.get(q["id"])
            if not s:
                return (1, 0.0)
            return (0 if not s["latest_correct"] else 2, s["correct"]/s["total"])
        pool.sort(key=key)
    if mode=="Simulacro":
        # Interleave topics, prioritizing different cases and sets of alternatives.
        groups=defaultdict(list)
        for q in pool:
            groups[q["tema"]].append(q)
        ordered=[]
        while groups:
            for topic in list(groups):
                ordered.append(groups[topic].pop())
                if not groups[topic]:
                    del groups[topic]
        seen=set()
        distinct,extra=[],[]
        for q in ordered:
            key=(q["id"].rsplit("-",1)[0] if q["id"].startswith("C") else
                 tuple(sorted(q["opcion_"+letter] for letter in "abcd")))
            (extra if key in seen else distinct).append(q)
            seen.add(key)
        pool=distinct+extra
    return pool[:count]


def new_quiz(questions, mode, minutes, now=None):
    started = time.time() if now is None else now
    return {"id": uuid.uuid4().hex, "questions": questions, "answers": {},
            "started": started, "deadline": started + minutes*60 if minutes else None,
            "mode": mode, "position": 0}


def finish(quiz, reason, path: Path = DB, now=None):
    now = time.time() if now is None else now
    finished = min(now, quiz["deadline"]) if quiz["deadline"] is not None else now
    items = []
    for q in quiz["questions"]:
        answer = quiz["answers"].get(q["id"])
        items.append({"question": {k: q[k] for k in FIELDS}, "answer": answer,
                      "is_correct": answer == q["correcta"]})
    with connection(path) as c:
        c.execute("INSERT OR IGNORE INTO attempts VALUES (?,?,?,?,?,?,?)",
                  (quiz["id"], quiz["started"], finished, quiz["mode"],
                   max(0, int(finished - quiz["started"])), reason, json.dumps(items, ensure_ascii=False)))
    return next(a for a in history(path) if a["id"] == quiz["id"])


def topic_stats(attempts):
    totals = defaultdict(lambda: {"Respondidas": 0, "Aciertos": 0, "Preguntas": 0})
    for attempt in attempts:
        for item in attempt["items"]:
            row = totals[item["question"]["tema"]]
            row["Preguntas"] += 1
            row["Respondidas"] += int(item["answer"] is not None)
            row["Aciertos"] += int(item["is_correct"])
    return [{"Tema": k, **v, "Acierto (%)": round(v["Aciertos"]/v["Preguntas"]*100, 1)}
            for k, v in sorted(totals.items())]


def export_backup(path: Path = DB):
    return json.dumps({"version": 1, "questions": bank(path, True),
                       "attempts": history(path)}, ensure_ascii=False, indent=2).encode("utf-8")


def validate_backup(raw):
    try:
        data = json.loads(raw)
        if data["version"] != 1 or not isinstance(data["questions"], list) or not isinstance(data["attempts"], list):
            raise ValueError("Versión de respaldo no reconocida.")
        if data["questions"]:
            parse_csv(csv_bytes(data["questions"]))
        if any(q.get("active") not in (0, 1) for q in data["questions"]):
            raise ValueError("Estado de pregunta no válido.")
        ids = set()
        for a in data["attempts"]:
            if not isinstance(a["id"], str) or a["id"] in ids or not a["items"]:
                raise ValueError("Intento inválido o duplicado.")
            ids.add(a["id"])
            if not isinstance(a["started"], (int, float)) or not isinstance(a["finished"], (int, float)):
                raise ValueError("Fechas no válidas.")
            if a["finished"] < a["started"] or not isinstance(a["duration"], int) or a["duration"] < 0:
                raise ValueError("Duración no válida.")
            if not isinstance(a["mode"], str) or not isinstance(a["reason"], str):
                raise ValueError("Modo no válido.")
            parse_csv(csv_bytes([i["question"] for i in a["items"]]))
            for i in a["items"]:
                if i["answer"] not in (None, *LETTERS) or i["is_correct"] != (i["answer"] == i["question"]["correcta"]):
                    raise ValueError("Respuesta o calificación no válida.")
        return data
    except (KeyError, TypeError, csv.Error, json.JSONDecodeError) as exc:
        raise ValueError("El archivo no es un respaldo válido.") from exc


def restore_backup(data, path: Path = DB):
    # Atomic replace. The UI requires explicit confirmation.
    with connection(path) as c:
        c.execute("DELETE FROM questions"); c.execute("DELETE FROM attempts")
        _insert(c, data["questions"])
        c.executemany("UPDATE questions SET active=? WHERE id=?",
                      [(q["active"], q["id"]) for q in data["questions"]])
        c.executemany("INSERT INTO attempts VALUES (?,?,?,?,?,?,?)",
                      [(a["id"], a["started"], a["finished"], a["mode"], a["duration"],
                        a["reason"], json.dumps(a["items"], ensure_ascii=False)) for a in data["attempts"]])
        c.execute("INSERT OR REPLACE INTO settings VALUES ('seeded','1')")
