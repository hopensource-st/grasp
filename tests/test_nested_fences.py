"""Documentos Markdown con bloques de código dentro: el bloque interior no debe cerrar el documento."""
from grasp.logic.merging import merge_markdown
from grasp.logic.reply_parser import normalize_fences, parse_edits

F = "`" * 3  # tres comillas invertidas, para no liar este propio archivo

# Como en la conversación real: REQUISITOS.md con el árbol de carpetas en un bloque sin lenguaje
REPLY = (f"Aquí tienes el documento:\n\n### archivo: REQUISITOS.md\n{F}markdown\n# YueCalendar\n## Objetivo\nUn calendario.\n\n"
         f"## Arquitectura de Carpetas y Archivos\n{F}\nYueCalendar/\n├── app/\n└── REQUISITOS.md\n{F}\n\n"
         f"## Plan de implementación\n- [ ] Crear estructura de directorios.\n{F}\n\nAhora incluye la arquitectura.\n")


def test_el_documento_entero_llega_al_archivo():
    edits = parse_edits(REPLY, known_paths=["REQUISITOS.md"])
    assert [e.path for e in edits] == ["REQUISITOS.md"]
    content = edits[0].content
    assert "YueCalendar/\n├── app/" in content and "- [ ] Crear estructura de directorios." in content
    assert content.count(F) == 2  # el árbol sigue en su bloque dentro del documento


def test_bloques_seguidos_no_se_tragan_entre_si():
    two = f"{F}markdown\n# Doc\n{F}\n\nY el código:\n\n{F}python\nx = 1\n{F}\n"
    assert normalize_fences(two) == two  # sin bloques dentro: no se toca nada
    nested_then_code = (f"{F}markdown\n# Doc\n{F}mermaid\ngraph TD\n{F}\nfin\n{F}\n\n{F}python\nx = 1\n{F}\n")
    fixed = normalize_fences(nested_then_code)
    assert fixed.startswith("~~~markdown\n# Doc\n" + F + "mermaid") and "fin\n~~~\n\n" + F + "python" in fixed


def test_a_medias_o_raro_se_deja_igual():
    partial = f"{F}markdown\n# Doc\n{F}\nárbol a medias"  # mientras llega la respuesta
    assert normalize_fences(partial) == partial
    assert normalize_fences("sin bloques") == "sin bloques"


def test_marca_suelta_de_mas():  # como la respuesta real: cierra el documento y deja otra marca al final
    reply = (f"{F}markdown\n## Arquitectura\n\n{F}\nYueCalendar/\n└── app/\n{F}\n\n## Requisitos funcionales\n"
             f"1. Registro de ciclos.\n{F}\n\nTexto.\n{F}\n\nPuedes copiarlo.\n")
    fixed = normalize_fences(reply)
    assert fixed.startswith("~~~markdown\n") and "1. Registro de ciclos.\n~~~\n" in fixed
    assert fixed.endswith("Texto.\n\n\nPuedes copiarlo.\n")  # la marca suelta se quita: la frase no sale como código


DOC = ("# YueCalendar\n\n## Objetivo\nUn calendario.\n\n## Requisitos funcionales\n1. Registro.\n\n"
       "## Plan de implementación\n- [ ] Crear estructura.\n")


def test_markdown_solo_con_la_seccion_nueva_no_borra_las_demas():
    new = f"## Arquitectura\n\n{F}\nYueCalendar/\n└── app/\n{F}\n"
    merged = merge_markdown(DOC, new)
    assert merged.startswith("# YueCalendar\n") and "## Plan de implementación\n- [ ] Crear estructura." in merged
    assert merged.index("## Plan de implementación") < merged.index("## Arquitectura")  # al final: no tenía anterior
    with_prev = "## Requisitos funcionales\n1. Registro.\n2. Alertas.\n\n" + new  # cambia una y añade otra detrás
    merged = merge_markdown(DOC, with_prev)
    assert "2. Alertas." in merged and merged.count("## Requisitos funcionales") == 1
    assert merged.index("## Requisitos funcionales") < merged.index("## Arquitectura") < merged.index("## Plan")
    assert merge_markdown(DOC, DOC.replace("Un calendario.", "Otro.")) is None  # documento entero: no se encaja


def test_editar_requisitos_con_una_seccion_conserva_el_resto(tmp_path):
    from grasp.models.code_edit import plan_changes
    from grasp.models.file_change import FileEdit
    from grasp.models.workspace import Workspace
    (tmp_path / "REQUISITOS.md").write_text(DOC, encoding="utf-8")
    changes, errors = plan_changes(Workspace(tmp_path), [FileEdit("REQUISITOS.md", "## Arquitectura\nMVC.\n")],
                                   seen=["REQUISITOS.md"])
    assert errors == [] and changes[0].merged
    assert "## Plan de implementación" in changes[0].new and "## Arquitectura\nMVC." in changes[0].new
