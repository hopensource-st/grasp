from grasp.logic.merging import replace_once
from grasp.logic.reply_parser import parse_edits, split_replacements
from grasp.models.code_edit import apply_replacements
from grasp.models.workspace import Workspace

JS = 'function pintar() {\n  lista();\n  boton.style.background = "#888";\n}\n\nfunction otra() {}\n'


def test_cambia_solo_el_trozo_exacto():
    new, problem = replace_once(JS, '  boton.style.background = "#888";\n', '  boton.style.background = "#2e7d32";\n')
    assert problem == "" and '"#2e7d32"' in new and "function otra" in new and new.count("\n") == JS.count("\n")


def test_encuentra_el_trozo_aunque_cambie_la_sangria():
    new, problem = replace_once(JS, 'boton.style.background = "#888";\n', 'boton.style.background = "red";\nlog();\n')
    assert problem == ""
    assert '  boton.style.background = "red";\n  log();\n}' in new  # con la sangría del archivo


def test_no_toca_nada_si_no_lo_encuentra_o_se_repite():
    assert replace_once(JS, "no existe\n", "x")[1] == "no encuentro el trozo a buscar"
    assert replace_once("a\nb\na\nb\n", "a\nb\n", "c\n")[1] == "el trozo a buscar aparece varias veces"
    assert replace_once(JS, "\n", "x")[1]  # vacío


def test_quitar_lineas():
    new, problem = replace_once(JS, "  lista();\n", "")
    assert problem == "" and "lista" not in new


def test_lee_los_bloques_aunque_vengan_entre_comillas_y_sin_repetir_la_ruta():
    reply = ('- `static/app.js`: botón en verde.\n\narchivo: static/app.js\n```js\n<<<<<<< BUSCAR\n'
             '  boton.style.background = "#888";\n=======\n  boton.style.background = "#2e7d32";\n'
             '>>>>>>> REEMPLAZAR\n```\n\n```js\n<<<<<<< BUSCAR\nfunction otra() {}\n=======\n'
             'function otra() { return 1; }\n>>>>>>> REEMPLAZAR\n```\n\nborrar: static/viejo.js\n')
    blocks, rest = split_replacements(reply, ["static/app.js", "static/viejo.js"])
    assert [b.path for b in blocks] == ["static/app.js", "static/app.js"]  # el segundo hereda la ruta
    assert "BUSCAR" not in rest and "```" not in rest
    assert [(e.path, e.content) for e in parse_edits(rest, known_paths=["static/viejo.js"])] == [("static/viejo.js", None)]


def test_aplica_los_trozos_en_memoria_y_un_fallo_deja_el_archivo_como_estaba(tmp_path):
    (tmp_path / "app.js").write_text(JS, encoding="utf-8")
    (tmp_path / "b.js").write_text("uno\n", encoding="utf-8")
    ws = Workspace(tmp_path)
    reply = ("archivo: app.js\n<<<<<<< BUSCAR\n  lista();\n=======\n  lista(true);\n>>>>>>> REEMPLAZAR\n"
             "archivo: b.js\n<<<<<<< BUSCAR\ndos\n=======\ntres\n>>>>>>> REEMPLAZAR\n")
    edits, errors = apply_replacements(ws, split_replacements(reply, ["app.js", "b.js"])[0])
    assert [e.path for e in edits] == ["app.js"] and "lista(true)" in edits[0].content
    assert len(errors) == 1 and "b.js" in errors[0]
    assert (tmp_path / "app.js").read_text(encoding="utf-8") == JS  # aún no se ha escrito nada
