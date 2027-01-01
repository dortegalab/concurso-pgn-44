from __future__ import annotations
import hmac, json, uuid
from pathlib import Path
import random
import os
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
import engine as e

st.set_page_config(page_title="Escuela PGN · Formación y práctica", page_icon="📚", layout="wide")
st.markdown("""
<style>
.block-container{max-width:1100px;padding-top:3.6rem}
[data-testid="stMetric"]{background:var(--secondary-background-color);border:1px solid #DDE5E9;border-radius:12px;padding:14px 18px}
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
    st.caption("ESCUELA PGN     /     EDICIÓN 5")
    with st.form("login"):
        value = st.text_input("Contraseña de acceso", type="password")
        if st.form_submit_button("Entrar", type="primary"):
            if hmac.compare_digest(value.encode(), password.encode()):
                st.session_state.authenticated = True
                st.rerun()
            st.error("Contraseña incorrecta.")
    st.stop()


authenticate()
@st.cache_data
def load_bank(raw):
    return e.parse_csv(raw)

root = Path(__file__).parent
ss = st.session_state
ss.setdefault("track", "44")
ss.setdefault("histories", {"44": [], "142": []})
roles = {"44": "Asesor 1AS-19", "142": "Profesional Universitario 3PU-17"}
def switch(track):
    if ss.get("quiz") or track == ss.track:
        return
    ss.histories[ss.track] = ss.runs
    ss.update(track=track, runs=ss.histories[track], last_result=None, show_result=False, page="Inicio")

track = ss.track
data = root / "data"
common = set(json.loads((data / "comunes.json").read_text()))
old = load_bank((data / "banco44.csv").read_bytes())
cases = load_bank((data / "casos.csv").read_bytes())
questions = [q for q in old if track=="44" or q["id"] in common]
questions += [q for q in cases if q["id"].startswith(f"C{track}-")]
practice_topics=list(dict.fromkeys(q["tema"] for q in questions))
general=json.loads((data/"formacion.json").read_text(encoding="utf8"))
skills=json.loads((data/"competencias.json").read_text(encoding="utf8"))[track]
fresh=load_bank((data/"nuevas.csv").read_bytes())
questions.extend(q for q in fresh if q["id"].startswith(("G",f"H{track}-")))
behavior=[q for q in questions if q["id"].startswith("H")]
def workbook():
    name=f"Cuaderno_{track}.pdf"
    st.download_button("Descargar cuaderno · PDF", (data/name).read_bytes(),name,"application/pdf")
backup_format = f"PGN{track}-personal-1"
lookup = {q["id"]: q for q in questions}
def result_row(run):
    pairs = run["answers"]
    items = [{"question":lookup[k], "answer":v,"is_correct":v==lookup[k]["correcta"]} for k,v in pairs]
    right=sum(i["is_correct"] for i in items)
    return {**run, "items":items, "total":len(items), "correct":right, "answered":sum(i["answer"] is not None for i in items), "score":round(100*right/len(items),1)}

def validate_progress(raw, expected="PGN44-personal-1"):
    if len(raw)>12_000_000:
        raise ValueError()
    d=json.loads(raw)
    if d["format"]!=expected or type(d["runs"])!=list or len(d["runs"])>1000:
        raise ValueError()
    clean=[]
    for x in d["runs"]:
        if x["mode"] not in ("Diagnóstico","Simulacro","Práctica adaptativa","Repasar errores") or x["reason"] not in ("Tiempo agotado","Finalizado"):
            raise ValueError()
        if type(x["finished"]) not in (int,float) or not 0<x["finished"]<4102444800 or type(x["duration"])!=int or not 0<=x["duration"]<=31536000:
            raise ValueError()
        pairs=x["answers"]
        if type(pairs)!=list or not 1<=len(pairs)<=len(lookup) or any(type(a)!=list or len(a)!=2 or a[0] not in lookup or a[1] not in [None,*"ABCD"] for a in pairs) or len(set(a[0] for a in pairs))!=len(pairs):
            raise ValueError()
        clean.append(dict(id=uuid.uuid4().hex,**{k:x[k] for k in ("finished","duration","reason","mode","answers")}))
    return clean
ss = st.session_state
ss.setdefault("runs", [])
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
    end=min(time.time(),quiz["deadline"] or time.time())
    run=dict(id=quiz["id"],finished=end,duration=max(0,int(end-quiz["started"])),mode=quiz["mode"],reason=reason,answers=[[q["id"],quiz["answers"].get(q["id"])] for q in quiz["questions"]])
    ss.runs.insert(0,run)
    del ss.runs[1000:]
    ss.last_result=result_row(run)
    ss.quiz = None
    ss.show_result = True


if ss.quiz and ss.quiz["deadline"] and time.time() >= ss.quiz["deadline"]:
    complete("Tiempo agotado")
    ss.page = "Practicar"


with st.sidebar:
    st.caption("ESCUELA PGN     /     EDICIÓN 5")
    st.caption(f"{track}-2026 · {roles[track]}")
    other = "142" if track=="44" else "44"
    st.button(f"Cambiar a {other}-2026",on_click=switch,args=(other,), disabled=bool(ss.quiz))
    if ss.quiz:
        st.caption("Finaliza el ejercicio para cambiar de convocatoria.")
    st.radio("Menú", ["Inicio", "Formación", "Comportamentales", "Practicar", "Guía y fuentes", "Mi progreso", "Banco de preguntas", "Respaldos"],
             key="page", label_visibility="collapsed")
    st.divider()
    st.caption("Progreso de esta sesión. Antes de recargar o cerrar, guarda tu archivo en Respaldos.")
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
    st.caption("Resultado de práctica independiente. Las omisiones se cuentan como errores. Los criterios situacionales no equivalen a una escala psicométrica oficial.")
    if result["mode"]=="Diagnóstico":
        st.dataframe(pd.DataFrame(e.topic_stats([result])), hide_index=True)
        st.caption("Un diagnóstico breve da una primera señal. Amplía la práctica antes de inferir dominio.")
    with st.expander("Revisar respuestas", expanded=True):
        only_errors = st.checkbox("Mostrar solo errores y omisiones", value=True,
                                  key=f'errors_{result["id"]}')
        for i, item in enumerate(result["items"], 1):
            if only_errors and item["is_correct"]:
                continue
            q = item["question"]
            st.write(f'{i}. '+q["pregunta"].replace("$",r"\$"))
            if item["is_correct"]:
                st.success(f'Correcta: {item["answer"]}. {q[f"opcion_{item["answer"].lower()}"]}')
            else:
                answer = item["answer"]
                selected = f'{answer}. {q[f"opcion_{answer.lower()}"]}' if answer else "Sin respuesta"
                st.error(f'Tu respuesta: {selected}')
                letter = q["correcta"]
                st.success(f'Respuesta correcta: {letter}. {q[f"opcion_{letter.lower()}"]}')
            st.markdown(q["explicacion"])
            st.caption(q["fuente"])
            st.divider()


attempts = [result_row(r) for r in ss.runs]
stats = e.mastery(attempts)
errors = [q for q in questions if q["id"] in stats and not stats[q["id"]]["latest_correct"]]
demo_count = sum(q["fuente"].startswith("Demostración original:") for q in questions)

if ss.page == "Inicio":
    st.caption("ESCUELA PGN    /    CONCURSO 2026    /    EDICIÓN 5")
    st.title("Elige tu ruta de estudio")
    st.caption("Material independiente · Casos ficticios · Selecciona una convocatoria para estudiar.")
    for col, (code, role) in zip(st.columns(2), roles.items()):
        with col.container(border=True):
            st.caption(f"CONVOCATORIA {code}-2026")
            st.subheader(role)
            st.write("Prevención y gestión territorial" if code=="44" else "Ambiente, tierras e intervención")
            st.button("En estudio" if code==track else f"Estudiar la {code}",key="choose"+code,
                      on_click=switch,args=(code,),disabled=bool(ss.quiz) or code==track,
                      type="primary" if code==track else "secondary",width="stretch")
    if ss.quiz:
        st.warning("Hay un ejercicio en curso. Finalízalo antes de cambiar de convocatoria.")
    if track=="44":
        st.write("El asesor ayuda a la procuraduría delegada a identificar riesgos en la gestión pública y a recomendar medidas para proteger los derechos de la ciudadanía y el ambiente.")
        st.markdown("**4 vacantes** · Ubicación inicial en **Bogotá** · Planta global")
        st.markdown("**Asignación mensual según la convocatoria (2025)** · $10.403.514 COP")
        with st.expander("Funciones, dependencias y requisitos"):
            st.markdown("""
    **¿Qué hace el asesor?**

    - Identifica riesgos y recomienda acciones preventivas con fundamento jurídico.
    - Revisa procesos de contratación pública seleccionados para vigilancia.
    - Prepara informes, proyectos de actos administrativos y respuestas a peticiones.
    - Participa en espacios de diálogo y concertación con entidades y comunidades.
    - Registra las actuaciones y apoya el Sistema Integral de Prevención.

    **¿Dónde están las vacantes?**

    Hay una plaza en Gestión y Gobernanza Territorial, otra en Asuntos Étnicos y una en cada una de las delegadas Primera y Tercera para la Vigilancia Preventiva de la Función Pública. La ubicación inicial puede cambiar.

    **¿Qué formación y experiencia se exigen?**

    Título universitario en Ciencias Políticas, Relaciones Internacionales, Antropología o Sociología, posgrado relacionado con las funciones y un año de experiencia profesional o docente. Se exige tarjeta profesional cuando la ley lo dispone.

    [Consultar la ficha oficial 44-2026 en el compilado de convocatorias](https://www.meritoconstruyendoexcelencia.com.co/COMPILADO%20DE%20CONVOCATORIAS%20VR03_28042026.pdf#page=257)
    """)
    else:
        st.write("El profesional apoya la vigilancia de la gestión pública y la intervención ante autoridades. Examina pruebas, proyecta decisiones y prepara informes para proteger derechos colectivos y el ambiente.")
        st.markdown("**5 vacantes** · Ubicación inicial en **Bogotá** · Planta global")
        st.markdown("**Asignación mensual según la convocatoria (2025)** · $8.972.318 COP")
        with st.expander("Funciones, dependencias y requisitos"):
            st.markdown("""
**¿Dónde están las vacantes?**

Dos plazas en Restitución de Tierras y tres en Asuntos Ambientales, Minero Energéticos y Agrarios. La ubicación puede cambiar.

**¿Qué hace el profesional?**

Adelanta las actuaciones preventivas y de intervención asignadas, apoya la preparación de decisiones y recursos, atiende consultas, orienta espacios ciudadanos y consolida informes y estadísticas. La conciliación extrajudicial administrativa requiere asignación especial y el cumplimiento de los requisitos correspondientes.

**¿Qué exige la ficha?**

Título universitario en Administración Ambiental, Ingeniería de Minas o Ecología, dos años de experiencia profesional o docente y tarjeta profesional cuando la ley la exija. Revisa las equivalencias en la convocatoria.

[Consultar ficha 142-2026](https://www.meritoconstruyendoexcelencia.com.co/COMPILADO%20DE%20CONVOCATORIAS%20VR03_28042026.pdf#page=795)
""")
    st.info("**Antes de cerrar o recargar**, termina el ejercicio y descarga el archivo JSON en **Respaldos → Guardar mi progreso**. Cada convocatoria tiene su propio archivo. Solo se guardan ejercicios finalizados.\n\n"
            "**Cuando vuelvas**, antes de empezar otro ejercicio, sube el último JSON en **Respaldos**, marca **Reemplazar mi historial de esta sesión** y pulsa **Recuperar progreso**.")
    for col, label, target in zip(st.columns(3),["Abrir módulos de formación","Practicar competencias","Ir a Respaldos"],["Formación","Comportamentales","Respaldos"]):
        col.button(label,on_click=lambda dest=target:ss.update(page=dest),width="stretch")
    if not ss.quiz:
        st.caption("Para empezar, prueba un diagnóstico. Si ya tienes resultados, retoma el tema con más errores.")
    if errors and not ss.quiz:
        from collections import Counter
        weak,qty=Counter(q["tema"] for q in errors).most_common(1)[0]
        st.warning(f"Prioridad de repaso · {weak} · {qty} pendientes")
        def repeat():
            chosen=e.choose(errors,min(10,len(errors)),"Repasar errores",attempts)
            ss.update(quiz=e.new_quiz(chosen,"Repasar errores",0),page="Practicar",show_result=False)
        st.button("Repasar mis errores",on_click=repeat)
    st.caption("El porcentaje de aciertos no equivale al puntaje oficial.")
    a,b,c = st.columns(3)
    a.metric("Preguntas disponibles", len(questions))
    b.metric("Ejercicios completados", len(attempts))
    c.metric("Pendientes de repaso", len(errors))
    st.divider()
    st.subheader("Diagnóstico inicial")
    st.caption("La distribución es didáctica. Puedes combinar los tres bloques en Practicar.")
    def diagnostic(section):
        chosen=[]
        for title in section:
            group=[q for q in questions if q["tema"]==title]
            if title in general:
                chosen.append(random.choice(group))
            else:
                first=random.choice(group)
                rest=[q for q in group if q["subtema"]!=first["subtema"] and q["id"].rsplit("-",1)[0]!=first["id"].rsplit("-",1)[0]] or [q for q in group if q!=first]
                chosen.extend([first,random.choice(rest)])
        random.shuffle(chosen)
        ss.update(quiz=e.new_quiz(chosen,"Diagnóstico",0),show_result=False,page="Practicar")
    if ss.quiz:
        st.button("Retomar ejercicio",type="primary",on_click=lambda:ss.update(page="Practicar"))
    else:
        left,right=st.columns(2)
        left.button("Iniciar diagnóstico · 24 preguntas aplicadas",type="primary",on_click=diagnostic,args=(practice_topics,),width="stretch")
        right.button("Explorar los 15 temas comunes",on_click=diagnostic,args=(list(general),),width="stretch")
        st.button("Configurar práctica",on_click=lambda:ss.update(page="Practicar",show_result=False))
    with st.expander("Avance por tema"):
        for topic in [*general,*practice_topics,"Competencias comportamentales"]:
            group=[q for q in questions if q["tema"]==topic]
            seen=sum(q["id"] in stats for q in group)
            st.progress(seen/len(group),text=f"{topic} · {seen} de {len(group)} vistos")

    if demo_count:
        st.info(f"El banco incluye {demo_count} preguntas originales de demostración. No son preguntas oficiales ni representan el temario de una convocatoria concreta.")

elif ss.page == "Formación":
    st.title("Módulos de formación")
    st.caption(f"{track}-2026 · {roles[track]} · Lee, resuelve el ejemplo y practica con retroalimentación.")
    workbook()
    part=st.radio("Recorrido",["15 módulos comunes","12 temas de aplicación"],horizontal=True,key="part_"+track)
    lessons=general if part.startswith("15") else json.loads((data/"lecciones.json").read_text(encoding="utf8"))
    topics=list(general) if part.startswith("15") else practice_topics
    topic=st.selectbox("Tema de estudio",topics,key=f"lesson_{track}_{part}")
    group=[q for q in questions if q["tema"]==topic]
    goal,principle,example,answer,reading=lessons[topic]
    st.caption(f"UNIDAD {topics.index(topic)+1:02d} DE {len(topics)}")
    done=sum(q["id"] in stats for q in group)
    st.progress(done/len(group),text=f"{done} de {len(group)} preguntas vistas")
    st.subheader(topic)
    st.markdown("**Objetivo** · "+goal)
    st.markdown(principle.replace("$",r"\$"))
    st.info(example)
    with st.expander("Contrastar mi razonamiento"):
        st.write(answer)
    st.markdown(reading)
    def practice_unit(pool):
        chosen=e.choose(pool,min(5,len(pool)),"Práctica adaptativa",attempts)
        ss.update(quiz=e.new_quiz(chosen,"Práctica adaptativa",0),page="Practicar",show_result=False)
    if ss.quiz:
        st.button("Retomar ejercicio",on_click=lambda: ss.update(page="Practicar"))
    else:
        left,right=st.columns(2)
        left.button("Practicar el módulo",type="primary",on_click=practice_unit,args=(group,),width="stretch")
        def test_unit():
            selected=e.choose(group,min(len(group),10),"Simulacro",attempts)
            ss.update(page="Practicar",quiz=e.new_quiz(selected,"Simulacro",0),show_result=False)
        right.button("Evaluación al final",on_click=test_unit,width="stretch")
        st.caption(f"Práctica con explicación inmediata · {min(5,len(group))} preguntas. Evaluación con corrección al finalizar · {min(10,len(group))} preguntas del mismo banco.")
        if group[0]["id"].startswith("C"):
            st.divider()
            st.subheader("Taller de casos")
            st.caption("Cada situación incluye cinco preguntas de decisión, evidencia, argumentación, cálculo y lectura crítica.")
            names={q["id"][:-2]:q["pregunta"].split(" ¿")[0] for q in group if q["id"].endswith("-1")}
            pick=st.selectbox("Situación",list(names),format_func=lambda k:names[k][:95]+"…",key=f"case_{track}_{topic}")
            st.write(names[pick])
            def workshop():
                chosen=[q for q in group if q["id"][:-2]==pick]
                ss.update(quiz=e.new_quiz(chosen,"Simulacro",0),page="Practicar",show_result=False)
            st.button("Resolver el caso completo",on_click=workshop)
elif ss.page == "Comportamentales":
    st.title("Decisiones en el trabajo")
    st.caption(f"Convocatoria {track}-2026 · {roles[track]} · Apartado 6 de la ficha")
    st.write("Elige la acción que mejor responda al riesgo, a tu competencia y a la evidencia disponible. Las soluciones explican un criterio de estudio. La PGN no ha validado estas preguntas.")
    seen=sum(q["id"] in stats for q in behavior)
    st.progress(seen/len(behavior),text=f"{seen} de {len(behavior)} situaciones vistas")
    def scenario():
        chosen=random.sample(behavior,len(behavior))
        ss.update(page="Practicar",quiz=e.new_quiz(chosen,"Simulacro",0),show_result=False)
    if ss.quiz:
        st.button("Retomar ejercicio",on_click=lambda:ss.update(page="Practicar"))
    else:
        st.button("Resolver situaciones",on_click=scenario,type="primary")
    st.subheader("Qué observar en cada situación")
    for name,desc in skills.items():
        with st.container(border=True):
            st.markdown("**"+name+"**")
            st.write(desc)
    st.markdown("[Consultar ficha de la convocatoria](https://www.meritoconstruyendoexcelencia.com.co/COMPILADO%20DE%20CONVOCATORIAS%20VR03_28042026.pdf#page="+("257" if track=="44" else "795")+")")
elif ss.page == "Guía y fuentes":
    workbook()
    with st.expander("Alcance de la revisión del banco anterior"):
        st.write("Se revisaron los 650 registros de la edición 4. Se recalcularon 142 resultados, se cotejaron 228 preguntas por familias de reglas y se revisó la coherencia interna de 280 preguntas de caso. Este control es parcial y no certifica jurídicamente cada respuesta.")
        st.download_button("Descargar revisión de 650 preguntas",(data/"revision.csv").read_bytes(),"revision.csv","text/csv")

    guide=Path(__file__).with_name(f"Guia_{track}.md").read_text(encoding="utf-8")
    st.download_button("Descargar guía",guide,f"Guia_{track}.md")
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
        st.caption(q["tema"]+" · "+q["dificultad"]+" · "+q["id"])
        if q["id"].startswith("H"):
            st.caption("Situación ficticia · Criterio pedagógico independiente")
        if q["id"].startswith("C"):
            st.markdown("**Caso ficticio**")
            st.write(q["pregunta"])
        else:
            st.subheader(q["pregunta"].replace("$",r"\$"))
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
            st.markdown(q["explicacion"])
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
                section=st.selectbox("Contenido",["Todo el banco","Formación común","Aplicación","Comportamentales"],key=f"section_{track}_{mode}")
                if section!="Todo el banco":
                    source=[q for q in source if ("Formación común" if q["id"].startswith("G") else "Comportamentales" if q["id"].startswith("H") else "Aplicación")==section]
                topics = sorted({q["tema"] for q in source})
                selected_topics = st.multiselect("Temas (vacío = todos)", topics, key=f"topics_{track}_{mode}_{section}")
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
    st.caption("Este historial es personal. Descárgalo en Respaldos antes de cerrar la sesión.")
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
                           f"historial_pgn{track}.csv", "text/csv")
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
    st.caption("Busca también por código de pregunta, por ejemplo G01-1.")
    search = st.text_input("Buscar pregunta, tema, subtema o fuente")
    topics = st.multiselect("Filtrar temas", sorted({q["tema"] for q in questions}))
    filtered = [q for q in questions if (not topics or q["tema"] in topics)
                and search.casefold() in " ".join(str(q[k]) for k in ("id","pregunta","tema","subtema","fuente")).casefold()]
    if filtered:
        st.dataframe(pd.DataFrame(filtered)[["id","tema","subtema","dificultad","pregunta","fuente"]],
                     hide_index=True, width="stretch")
        selected = st.selectbox("Ver detalle", filtered, format_func=lambda q: f'{q["id"]} · {q["pregunta"][:90]}')
        with st.expander("Respuesta y explicación"):
            st.write(selected["pregunta"].replace("$",r"\$"))
            for l in e.LETTERS:
                st.write(f'{l}. {selected[f"opcion_{l.lower()}"]}')
            st.success(f'Respuesta correcta: {selected["correcta"]}')
            st.write(selected["explicacion"]); st.caption(selected["fuente"])
    else:
        st.info("No hay preguntas que coincidan con la búsqueda.")
    st.download_button("Exportar preguntas activas", e.csv_bytes(questions), f"preguntas_pgn{track}.csv", "text/csv")
    st.divider()
    st.caption("El banco es de consulta pública. Para proponer correcciones, indica el ID de la pregunta y la fuente en GitHub.")
    st.link_button("Ver repositorio", "https://github.com/dortegalab/concurso-pgn-44")
elif ss.page == "Respaldos":
    st.title(f"Mi archivo de progreso · {track}-2026")
    st.caption("Si estudias las dos convocatorias, guarda un archivo por cada una. El cambio de convocatoria conserva el historial mientras la sesión siga abierta.")
    st.write("Las respuestas solo se conservan en esta sesión. Si recargas o cierras la pestaña, puedes perderlas. Guarda los ejercicios finalizados para retomarlos otro día. Se conservan hasta 1.000 intentos recientes.")
    st.download_button("Guardar mi progreso",json.dumps(dict(format=backup_format,runs=ss.runs),ensure_ascii=False).encode(),f"progreso_pgn{track}.json","application/json",type="primary")
    if ss.histories[other]:
        st.download_button(f"Guardar también la {other}",json.dumps(dict(format=f"PGN{other}-personal-1",runs=ss.histories[other]),ensure_ascii=False).encode(),f"progreso_pgn{other}.json","application/json")
    st.subheader("Continuar desde un archivo")
    st.caption("El JSON reemplaza el historial de la convocatoria activa. El CSV solo sirve para consultar datos. La 44 también admite respaldos personales de la versión 3.")
    up=st.file_uploader("Archivo personal JSON",type=["json"],key="upload"+track)
    if ss.quiz:
        st.warning("Finaliza el ejercicio antes de recuperar un respaldo.")
    if up:
        try:
            clean=validate_progress(up.getvalue(),backup_format)
            st.write(f"{len(clean)} ejercicios finalizados")
            confirmed=st.checkbox("Reemplazar mi historial de esta sesión",key="confirm_"+str(hash(up.getvalue())))
            if st.button("Recuperar progreso",disabled=not confirmed or ss.quiz is not None):
                ss.runs=clean
                ss.last_result=None
                ss.show_result=False
                st.success("Historial actualizado. Abre Mi progreso.")
        except (ValueError,KeyError,TypeError,RecursionError,OverflowError):
            st.error("Archivo dañado o incompatible. Comprueba la convocatoria seleccionada. El historial no cambió.")
