from __future__ import annotations
import hmac
from pathlib import Path
import random
import os
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
import engine as e

st.set_page_config(page_title="Concurso PGN | Preparación", page_icon="📚", layout="wide")
st.markdown("""
<style>
.block-container{max-width:1100px;padding-top:2.1rem}
[data-testid="stMetric"]{background:white;border:1px solid #DDE5E9;border-radius:12px;padding:14px 18px}
[data-testid="stMetricValue"]{font-size:1.9rem}
h1{letter-spacing:-.035em} h2{letter-spacing:-.02em}
[data-testid="stSidebar"]{border-right:1px solid #DDE5E9}
</style>
""", unsafe_allow_html=True)


def authenticate():
    password = os.environ.get("APP_PASSWORD", "")
    if not password:
        try:
            password = str(st.secrets.get("APP_PASSWORD", ""))
        except (FileNotFoundError, KeyError):
            pass
    if not password:
        return
    if st.session_state.get("authenticated"):
        return
    st.title("Concurso PGN")
    with st.form("login"):
        value = st.text_input("Contraseña de acceso", type="password")
        if st.form_submit_button("Entrar", type="primary"):
            if hmac.compare_digest(value.encode(), password.encode()):
                st.session_state.authenticated = True
                st.rerun()
            st.error("Contraseña incorrecta.")
    st.stop()


authenticate()
e.init_db()
ss = st.session_state
ss.setdefault("quiz", None)
ss.setdefault("last_result", None)
ss.setdefault("page", "Inicio")
ss.setdefault("show_result", False)


def format_date(ts):
    return datetime.fromtimestamp(ts, tz=ZoneInfo("America/Bogota")).strftime("%d/%m/%Y %H:%M")


def complete(reason):
    quiz = ss.quiz
    if quiz["deadline"] and time.time() >= quiz["deadline"]:
        reason = "Tiempo agotado"
    ss.last_result = e.finish(quiz, reason)
    ss.quiz = None
    ss.show_result = True


if ss.quiz and ss.quiz["deadline"] and time.time() >= ss.quiz["deadline"]:
    complete("Tiempo agotado")
    ss.page = "Practicar"


with st.sidebar:
    st.title("Concurso PGN")
    st.caption("44-2026 · Asesor 1AS-19")
    st.radio("Menú", ["Inicio", "Guía y fuentes", "Practicar", "Mi progreso", "Banco de preguntas", "Respaldos"],
             key="page", label_visibility="collapsed")
    st.divider()
    st.caption("Sin API · Datos en SQLite")
    if ss.quiz:
        st.info("Tienes una práctica en curso. Puedes retomarla desde Practicar.")


def render_review(result):
    st.subheader("Resultado")
    if result["reason"] == "Tiempo agotado":
        st.warning("El tiempo del ejercicio finalizó.")
    a, b, c, d = st.columns(4)
    a.metric("Acierto", f'{result["score"]:.1f}%')
    b.metric("Correctas", f'{result["correct"]}/{result["total"]}')
    c.metric("Respondidas", f'{result["answered"]}/{result["total"]}')
    d.metric("Tiempo", f'{result["duration"]//60}:{result["duration"]%60:02d}')
    st.progress(result["score"]/100)
    st.caption("El porcentaje es de práctica, no una calificación oficial de la PGN. Las omisiones cuentan como no acertadas.")
    if result["mode"]=="Diagnóstico":
        st.dataframe(pd.DataFrame(e.topic_stats([result])), hide_index=True)
        st.caption("Dos casos por tema dan una primera señal. Amplía la práctica antes de inferir dominio.")
    with st.expander("Revisar respuestas", expanded=True):
        only_errors = st.checkbox("Mostrar solo errores y omisiones", value=True,
                                  key=f'errors_{result["id"]}')
        for i, item in enumerate(result["items"], 1):
            if only_errors and item["is_correct"]:
                continue
            q = item["question"]
            st.markdown(f'**{i}. {q["pregunta"]}**')
            if item["is_correct"]:
                st.success(f'Correcta: {item["answer"]}. {q[f"opcion_{item["answer"].lower()}"]}')
            else:
                answer = item["answer"]
                selected = f'{answer}. {q[f"opcion_{answer.lower()}"]}' if answer else "Sin respuesta"
                st.error(f'Tu respuesta: {selected}')
                letter = q["correcta"]
                st.success(f'Respuesta correcta: {letter}. {q[f"opcion_{letter.lower()}"]}')
            st.write(q["explicacion"])
            st.caption(q["fuente"])
            st.divider()


questions = e.bank()
attempts = e.history()
stats = e.mastery(attempts)
errors = [q for q in questions if q["id"] in stats and not stats[q["id"]]["latest_correct"]]
demo_count = sum(q["fuente"].startswith("Demostración original:") for q in questions)

if ss.page == "Inicio":
    st.title("Asesor 1AS-19 · Convocatoria 44")
    st.caption("Práctica independiente · El porcentaje de aciertos no equivale al puntaje oficial.")
    a,b,c = st.columns(3)
    a.metric("Preguntas disponibles", len(questions))
    b.metric("Ejercicios completados", len(attempts))
    c.metric("Pendientes de repaso", len(errors))
    st.divider()
    st.subheader("Diagnóstico por tema")
    blocks = {}
    for q in questions:
        if q["id"].startswith("PGN44-"):
            blocks.setdefault(q["tema"], []).append(q)
    def diagnostic():
        chosen = [q for group in blocks.values() for q in random.sample(group, 2)]
        random.shuffle(chosen)
        ss.quiz = e.new_quiz(chosen, "Diagnóstico", 0)
        ss.show_result = False
        ss.page = "Practicar"
    if ss.quiz:
        st.button("Retomar ejercicio", type="primary", on_click=lambda: ss.update(page="Practicar"))
    elif len(blocks)==6 and min(map(len,blocks.values()))>=2:
        st.write("Responde dos casos por tema, sin límite de tiempo. Al terminar podrás revisar las explicaciones y consultar cada norma.")
        st.button("Iniciar diagnóstico de 12 casos", type="primary", on_click=diagnostic)
    st.button("Configurar práctica", on_click=lambda: ss.update(page="Practicar",show_result=False))
    st.button("Ver guía y fuentes", on_click=lambda: ss.update(page="Guía y fuentes"))
    for topic, group in blocks.items():
        seen = sum(q["id"] in stats for q in group)
        st.progress(seen/len(group), text=f"{topic} · {seen} de {len(group)} vistos")
    if demo_count:
        st.info(f"El banco incluye {demo_count} preguntas originales de demostración. No son preguntas oficiales ni representan el temario de una convocatoria concreta.")

elif ss.page == "Guía y fuentes":
    guide=Path(__file__).with_name("Guia_44.md").read_text(encoding="utf-8")
    st.download_button("Descargar guía",guide,"Guia_44.md")
    st.markdown(guide)
elif ss.page == "Practicar":
    st.title("Practicar")
    if ss.quiz:
        quiz = ss.quiz
        n = len(quiz["questions"])
        pos = quiz["position"]
        q = quiz["questions"][pos]
        a,b = st.columns([2,1])
        a.caption(f'{quiz["mode"]} · Pregunta {pos+1} de {n}')
        @st.fragment(run_every="1s")
        def clock():
            if quiz["deadline"]:
                remaining = max(0, int(quiz["deadline"] - time.time() + 0.999))
                st.metric("Tiempo restante", f"{remaining//60:02d}:{remaining%60:02d}")
                if not remaining:
                    st.rerun()
            else:
                st.caption("Sin límite de tiempo")
        with b:
            clock()
        st.progress(len(quiz["answers"])/n, text=f'{len(quiz["answers"])} de {n} respondidas')
        st.caption(f'{q["tema"]}  /  {q["subtema"]} · {q["dificultad"]}')
        st.subheader(q["pregunta"])
        k = f'answer_{quiz["id"]}_{q["id"]}'
        def select_answer():
            if quiz["deadline"] and time.time() >= quiz["deadline"]:
                return
            value = ss.get(k)
            if value is None:
                quiz["answers"].pop(q["id"], None)
            else:
                quiz["answers"][q["id"]] = value
        def clear():
            if quiz["deadline"] and time.time() >= quiz["deadline"]:
                return
            quiz["answers"].pop(q["id"], None)
            ss.pop(k, None)
        selected = quiz["answers"].get(q["id"])
        if k not in ss and selected:
            ss[k] = selected
        st.radio("Selecciona una respuesta", list(e.LETTERS),
                 format_func=lambda l: f'{l}. {q[f"opcion_{l.lower()}"]}',
                 index=None, key=k, disabled=quiz["mode"]=="Práctica adaptativa" and selected is not None, on_change=select_answer, label_visibility="collapsed")
        if quiz["mode"] == "Práctica adaptativa" and selected:
            if selected == q["correcta"]:
                st.success("Respuesta correcta")
            else:
                st.error("Respuesta correcta · "+q["correcta"])
            st.write(q["explicacion"])
            st.caption(q["fuente"])
        else:
            st.button("Borrar respuesta", on_click=clear, disabled=selected is None)
        prev, next_, end = st.columns(3)
        prev.button("← Anterior", disabled=pos == 0,
                    on_click=lambda: quiz.update(position=pos-1), width="stretch")
        next_.button("Siguiente →", disabled=pos == n-1,
                     on_click=lambda: quiz.update(position=pos+1), width="stretch")
        end.button("Finalizar ejercicio", type="primary",
                   on_click=complete, args=("Finalizado",), width="stretch")
        with st.expander("Ir a una pregunta"):
            cols = st.columns(min(n, 8))
            for i, item in enumerate(quiz["questions"]):
                label = str(i+1) + (" ✓" if item["id"] in quiz["answers"] else "")
                cols[i % len(cols)].button(label, key=f"nav_{i}", on_click=lambda j=i: quiz.update(position=j),
                                           width="stretch", disabled=i == pos)
    else:
        if ss.last_result and ss.show_result:
            render_review(ss.last_result)
            st.button("Preparar otro ejercicio", type="primary",
                      on_click=lambda: ss.update(show_result=False))
        else:
            st.subheader("Configura tu ejercicio")
            if not questions:
                st.warning("El banco está vacío. Importa preguntas desde Banco de preguntas.")
            else:
                mode = st.segmented_control("Modo", ["Simulacro", "Práctica adaptativa", "Repasar errores"],
                                            default="Simulacro")
                if mode is None:
                    mode = "Simulacro"
                if mode=="Práctica adaptativa":
                    st.caption("La primera elección queda registrada. Recibirás la explicación al responder.")
                source = errors if mode == "Repasar errores" else questions
                topics = sorted({q["tema"] for q in source})
                selected_topics = st.multiselect("Temas (vacío = todos)", topics, key=f"topics_{mode}")
                selected_levels = st.multiselect("Dificultad (vacío = todas)", list(e.LEVELS))
                eligible = [q for q in source if (not selected_topics or q["tema"] in selected_topics)
                            and (not selected_levels or q["dificultad"] in selected_levels)]
                st.caption(f"{len(eligible)} preguntas disponibles con estos filtros.")
                if not eligible:
                    st.info("No hay preguntas para estos filtros. Cambia la selección o practica para generar errores de repaso.")
                else:
                    c1,c2 = st.columns(2)
                    count = c1.number_input("Número de preguntas", min_value=1, max_value=len(eligible),
                                         value=min(10,len(eligible)), step=1,
                                         key=f"count_{mode}_{len(eligible)}")
                    minutes = c2.number_input("Tiempo límite en minutos (0 = sin límite)", min_value=0,
                                              max_value=240, value=15 if mode == "Simulacro" else 0, step=1,
                                              key=f"time_{mode}")
                    if st.button("Iniciar ejercicio", type="primary"):
                        chosen = e.choose(eligible, int(count), mode, attempts)
                        ss.quiz = e.new_quiz(chosen, mode, int(minutes))
                        ss.show_result = False
                        st.rerun()

elif ss.page == "Mi progreso":
    st.title("Mi progreso")
    if not attempts:
        st.info("Completa un ejercicio para ver tus resultados y áreas de mejora.")
    else:
        total = sum(a["total"] for a in attempts)
        right = sum(a["correct"] for a in attempts)
        a,b,c = st.columns(3)
        a.metric("Acierto acumulado", f"{right/total*100:.1f}%")
        b.metric("Intentos", len(attempts))
        c.metric("Preguntas vistas", len(stats))
        st.caption("Acierto acumulado = aciertos ÷ preguntas de todos los intentos; las omisiones cuentan como no acertadas.")
        st.subheader("Evolución del desempeño")
        chart_df = pd.DataFrame({"Intento": range(1, len(attempts)+1),
                                 "Acierto (%)": [a["score"] for a in reversed(attempts)]})
        st.line_chart(chart_df, x="Intento", y="Acierto (%)", color="#176C67")
        st.subheader("Resultados por tema")
        st.dataframe(pd.DataFrame(e.topic_stats(attempts)), hide_index=True, width="stretch")
        st.subheader("Historial de ejercicios")
        summary = [{"Fecha": format_date(a["finished"]), "Modo": a["mode"], "Aciertos": a["correct"],
                    "Preguntas": a["total"], "Acierto (%)": a["score"], "Tiempo (s)": a["duration"]}
                   for a in attempts]
        st.dataframe(pd.DataFrame(summary), hide_index=True, width="stretch")
        st.download_button("Exportar historial CSV", e.csv_bytes(summary, tuple(summary[0])),
                           "historial_pgn.csv", "text/csv")
        selected_id = st.selectbox("Revisar un intento", [a["id"] for a in attempts],
            format_func=lambda id_: next(f'{format_date(a["finished"])} · {a["mode"]} · {a["score"]}%' for a in attempts if a["id"] == id_))
        render_review(next(a for a in attempts if a["id"] == selected_id))

elif ss.page == "Banco de preguntas":
    st.title("Banco de preguntas")
    a,b = st.columns(2)
    a.metric("Preguntas activas", len(questions))
    b.metric("Temas", len({q["tema"] for q in questions}))
    if demo_count:
        st.warning(f"{demo_count} preguntas de demostración, no oficiales.")
    st.subheader("Explorar")
    search = st.text_input("Buscar pregunta, tema, subtema o fuente")
    topics = st.multiselect("Filtrar temas", sorted({q["tema"] for q in questions}))
    filtered = [q for q in questions if (not topics or q["tema"] in topics)
                and search.casefold() in " ".join(str(q[k]) for k in ("pregunta","tema","subtema","fuente")).casefold()]
    if filtered:
        st.dataframe(pd.DataFrame(filtered)[["id","tema","subtema","dificultad","pregunta","fuente"]],
                     hide_index=True, width="stretch")
        selected = st.selectbox("Ver detalle", filtered, format_func=lambda q: f'{q["id"]} · {q["pregunta"][:90]}')
        with st.expander("Respuesta y explicación"):
            for l in e.LETTERS:
                st.write(f'{l}. {selected[f"opcion_{l.lower()}"]}')
            st.success(f'Respuesta correcta: {selected["correcta"]}')
            st.write(selected["explicacion"]); st.caption(selected["fuente"])
    else:
        st.info("No hay preguntas que coincidan con la búsqueda.")
    st.download_button("Exportar preguntas activas", e.csv_bytes(questions), "preguntas_pgn.csv", "text/csv")
    st.divider()
    st.subheader("Importar preguntas")
    st.caption("CSV UTF-8 con ID únicos, cuatro opciones, respuesta, dificultad, explicación y fuente verificable.")
    st.download_button("Descargar plantilla CSV", e.csv_bytes([]), "plantilla_preguntas.csv", "text/csv")
    uploaded = st.file_uploader("Selecciona el archivo CSV", type=["csv"])
    if uploaded is not None:
        try:
            rows = e.parse_csv(uploaded.getvalue())
            st.success(f"{len(rows)} preguntas válidas en formato. Verifica el contenido y las fuentes antes de importar.")
            if st.button("Añadir al banco", type="primary"):
                e.import_questions(rows); st.rerun()
        except ValueError as exc:
            st.error(str(exc))
    if demo_count:
        with st.expander("Retirar las preguntas de demostración"):
            st.write("Se ocultan del banco activo. El historial de prácticas no se elimina.")
            if st.button("Archivar demostraciones", disabled=ss.quiz is not None):
                e.archive_demo(); st.rerun()

elif ss.page == "Respaldos":
    st.title("Respaldos")
    st.write("Descarga una copia de tu banco, los resultados y las respuestas. En un alojamiento gratuito, el disco local puede reiniciarse.")
    st.download_button("Descargar respaldo JSON", e.export_backup(), "respaldo_concurso_pgn.json",
                       "application/json", type="primary")
    st.divider()
    st.subheader("Restaurar")
    st.warning("Restaurar sustituye el banco y el historial actuales. Descarga un respaldo antes de continuar.")
    file = st.file_uploader("Respaldo JSON generado por la aplicación", type="json")
    if file:
        try:
            data = e.validate_backup(file.getvalue())
            st.write(f'{len(data["questions"])} preguntas · {len(data["attempts"])} intentos')
            confirm = st.checkbox("Confirmo que deseo sustituir mis datos actuales.")
            if st.button("Restaurar respaldo", disabled=not confirm or ss.quiz is not None):
                e.restore_backup(data)
                ss.last_result = None
                ss.show_result = False
                st.rerun()
        except ValueError as exc:
            st.error(str(exc))
