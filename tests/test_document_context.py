"""Contexto por secciones: qué parte de los documentos y del mapa va al modelo cuando no caben enteros."""
from grasp.domain.conversation import estimate_tokens
from grasp.domain.project_profile import MVC
from grasp.logic.document_context import condense, cut, fit_map, split_sections
from grasp.logic.tutor_context import Situation, build

MEMORY = 9216  # el modelo local «Potente»
REQS = "# Agenda\n## Aclarar\nx\n## Requisitos funcionales\nx\n## Escala\nx\n"


def card(i: int) -> str:
    return (f"### Ficha{i}\n- Rol: dominio\n- Responsabilidad: hace la cosa {i}.\n"
            f"- Atributos: dato{i}_a (texto), dato{i}_b (número), dato{i}_c (fecha)\n"
            f"- Métodos: calcular{i}(x): devuelve el total de la cosa {i}, validar{i}(): falla si falta algo\n"
            f"- Colabora con: Ficha{(i + 1) % 30}\n- Invariantes: el dato {i} nunca está vacío.\n\n")


BIG_DESIGN = ("# Diseño\n\n## Contratos\n" + "Una operación larga de ejemplo con su explicación.\n" * 60
              + "\n## Fichas de clase\n\n" + "".join(card(i) for i in range(30))
              + "## Decisiones del proyecto\n- SQLite y no un servidor: una sola persona.\n")


def _documents(tutor) -> str:
    return "\n".join(m.content for m in tutor.context if "DISEÑO.md" in m.content)


def test_con_30_fichas_va_entera_la_que_se_pregunta_y_del_resto_el_indice():
    tutor = build(Situation(MVC, has_workspace=True, requirements=REQS, design=BIG_DESIGN,
                            question="¿Qué hace Ficha17 y cómo la pruebo?", memory_tokens=MEMORY))
    design = _documents(tutor)
    assert "- Atributos: dato17_a (texto)" in design  # la ficha de la pregunta, entera
    assert "- Ficha3: hace la cosa 3." in design and "dato3_a" not in design  # las demás, solo el índice
    assert "No cabe entero en tu memoria" in design
    assert "SQLite y no un servidor" in design  # las decisiones van siempre
    assert "Una operación larga de ejemplo" in design  # toca la arquitectura: los contratos, de los que parte, enteros
    assert estimate_tokens(_documents(tutor)) <= MEMORY // 4  # lo que le toca, encabezados incluidos


def test_va_entera_la_seccion_de_la_que_parte_la_parte_actual():
    contracts = "# Diseño\n## Contratos\n" + "Operación larga.\n" * 300 + "## Notas\n" + "Nota larga.\n" * 900
    tutor = build(Situation(MVC, has_workspace=True, requirements=REQS, design=contracts, memory_tokens=MEMORY))
    assert "## Contratos (resumida)" not in _documents(tutor)  # toca la arquitectura, que parte de los contratos
    assert "## Notas (resumida)" in _documents(tutor)
    later = contracts.replace("## Notas", "## Arquitectura de alto nivel\nx\n## Datos\nUna tabla.\n## Notas")
    tutor = build(Situation(MVC, has_workspace=True, requirements=REQS, design=later, memory_tokens=MEMORY))
    assert "## Contratos (resumida)" in _documents(tutor) and "## Datos\nUna tabla." in _documents(tutor)


def test_con_plan_va_entero_el_plan():
    design = BIG_DESIGN + "## Plan de implementación\n- [x] Uno\n- [ ] Dos\n"
    tutor = build(Situation(MVC, has_workspace=True, requirements=REQS, design=design, memory_tokens=MEMORY))
    assert "- [ ] Dos" in _documents(tutor) and "## Contratos (resumida)" in _documents(tutor)


def test_las_fichas_de_los_archivos_marcados_van_enteras():
    tutor = build(Situation(MVC, has_workspace=True, requirements=REQS, design=BIG_DESIGN, question="Revisa esto",
                            files=("models/ficha5.py",), memory_tokens=MEMORY))
    assert "dato5_a" in _documents(tutor) and "dato6_a" not in _documents(tutor)


def test_si_cabe_va_entero_y_sin_aviso():
    tutor = build(Situation(MVC, has_workspace=True, requirements=REQS, design="# Diseño\n## Contratos\nx\n",
                            memory_tokens=MEMORY))
    assert "## Contratos\nx" in _documents(tutor) and "No cabe" not in _documents(tutor)
    unlimited = build(Situation(MVC, has_workspace=True, requirements=REQS, design=BIG_DESIGN))  # sin memoria: entero
    assert "dato3_a" in _documents(unlimited)


def test_nunca_pasa_de_lo_que_le_toca_aunque_la_parte_actual_sea_enorme():
    huge = "# Diseño\n## Plan de implementación\n" + "".join(f"- [ ] Paso {i} con mucho texto de ejemplo\n" for i in range(3000))
    tutor = build(Situation(MVC, has_workspace=True, requirements=REQS, design=huge, memory_tokens=MEMORY))
    assert estimate_tokens(_documents(tutor)) <= MEMORY // 4
    assert "cortado aquí" in _documents(tutor)


def test_un_titulo_dentro_de_codigo_no_parte_secciones():
    preamble, sections = split_sections("# T\nintro\n## A\n```\n## no\n```\n## B\nb")
    assert preamble == "# T\nintro" and [h for h, _ in sections] == ["A", "B"]


def test_condensar_deja_titulo_indice_y_lo_pedido():
    text = condense(BIG_DESIGN, keep=lambda h: h.startswith("Decisiones"), relevant=lambda n: n == "Ficha2")
    assert text.startswith("# Diseño\n## Contratos (resumida)\n## Fichas de clase (índice)")
    assert "dato2_a" in text and "- Ficha4: hace la cosa 4." in text


def test_el_mapa_se_resume_por_pasos():
    files = "".join(f"- `models/archivo{i}.py`: hace la cosa {i} con bastante detalle para ocupar sitio.\n"
                    f"  - Clases: `Clase{i}`\n" for i in range(200))
    project_map = "# Arquitectura: agenda\n\n## Modelo\n\n" + files + "\n## Conexiones\n\n```mermaid\nflowchart LR\n```\n"
    assert fit_map(project_map, None, lambda p: False) == (project_map, False)
    listed, condensed = fit_map(project_map, 6000, lambda p: False)
    assert condensed and "Clases:" not in listed and "mermaid" not in listed and "archivo150.py" in listed
    only, _ = fit_map(project_map, 300, lambda p: p == "models/archivo7.py")
    assert "archivo7.py" in only and "archivo8.py" not in only


def test_el_mapa_resumido_lleva_los_archivos_que_nombra_la_pregunta():
    files = "".join(f"- `models/archivo{i}.py`: {'x' * 120}\n" for i in range(300))
    tutor = build(Situation(MVC, has_workspace=True, project_map="# Arquitectura\n## Modelo\n" + files,
                            question="¿Qué hace archivo42?", memory_tokens=MEMORY))
    text = tutor.context[0].content
    assert "Resumido para que quepa" in text and "archivo42.py" in text and "archivo43.py" not in text


def test_cortar_avisa():
    assert cut("corto", 100) == "corto"
    assert cut("x" * 3000, 50).endswith("cortado aquí para que quepa en tu memoria]")
    assert estimate_tokens(cut("x" * 3000, 50)) <= 50
