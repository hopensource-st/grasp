"""Avisos del diseño y de los datos (logic/design_checks.py) y el modelo de datos (domain/data_model.py)."""
from pathlib import Path

from grasp.domain.data_model import parse_er, parse_sql
from grasp.domain.design import Card, Design, Relation
from grasp.logic.design_checks import data_checks, design_checks, two_jobs
from grasp.logic.diagrams import design_views

ROOT = Path(__file__).parent.parent


def card(name, role="", responsibility="hace una cosa.", collaborators=(), invariants="x"):
    return Card(name, role, responsibility, collaborators=tuple(collaborators), invariants=invariants)


def whats(checks):
    return [c.what for c in checks]


def test_la_y_solo_avisa_si_une_dos_acciones():
    assert two_jobs("atiende una pregunta: pide el contexto, habla con la IA y guarda la conversación.")
    assert two_jobs("convierte la respuesta en cambios y los deshace.")
    assert not two_jobs("las partes del proceso (nivel sistema y nivel objetos) y en cuál está.")
    assert not two_jobs("convierte el diseño en vistas: fichas, clases, secuencia y estados.")
    assert not two_jobs("mapa, plan, «Comprobar» y «Paso hecho».")


def test_cohesion_acoplamiento_y_fichas_que_faltan():
    many = card("Centro", collaborators=["A", "B", "C", "D", "E"], responsibility="pide datos y guarda el resultado.")
    found = whats(design_checks((many, card("A")), ()))
    assert any("dos trabajos" in w for w in found)
    assert "«Centro» necesita a 5 clases." in found
    assert "«Centro» colabora con «B», «C», «D» y «E», sin ficha." in found  # un solo aviso por ficha


def test_flechas_entre_roles_hacia_dentro():
    cards = (card("Contacto", "dominio", collaborators=["Repositorio"]), card("Repositorio", "efectos"),
             card("Vista", "frontera", collaborators=["Repositorio"]), card("Servicio", "coordinación", collaborators=["Repositorio"]))
    found = whats(design_checks(cards, ()))
    assert "«Contacto» (dominio) necesita a «Repositorio» (efectos)." in found
    assert "«Vista» (frontera) necesita a «Repositorio» (efectos)." in found
    assert not any(w.startswith("«Servicio»") for w in found)  # coordinación puede usar efectos


def test_ciclos_herencia_e_interfaces():
    cards = tuple(card(n) for n in ("A", "B", "C", "D", "E", "Almacen", "Sqlite"))
    relations = (Relation("A", "usa", "B"), Relation("B", "usa", "C"), Relation("C", "usa", "A"),
                 Relation("E", "hereda de", "D"), Relation("D", "hereda de", "C"), Relation("C", "hereda de", "B"),
                 Relation("Sqlite", "implementa", "Almacen"))
    found = whats(design_checks(cards, relations))
    assert "Ciclo de dependencias: A → B → C → A." in found
    assert sum(w.startswith("Ciclo") for w in found) >= 1 and len(set(found)) == len(found)  # sin repetidos
    assert "Herencia de 3 niveles: E → D → C → B." in found
    assert "La interfaz «Almacen» solo la implementa «Sqlite»." in found


def test_dominio_sin_invariantes():
    found = whats(design_checks((card("Contacto", "Dominio", invariants=""),), ()))
    assert found == ["«Contacto» es de dominio y no tiene invariantes."]
    assert all(c.why and c.fix for c in design_checks((card("Contacto", "dominio", invariants=""),), ()))


ER = """erDiagram
  CLIENTES ||--o{ PEDIDOS : hace
  PEDIDOS }o--|| TIENDAS : en
  CLIENTES {
    INTEGER id PK
    TEXT telefono1
    TEXT telefono2
  }
  PEDIDOS {
    INTEGER cliente_id FK
    INTEGER tienda_id FK "índice"
  }
"""


def test_avisos_del_modelo_de_datos():
    found = whats(data_checks(parse_er(ER, "DISEÑO.md")))
    assert "La tabla «PEDIDOS» no tiene clave primaria." in found
    assert "La clave foránea «PEDIDOS.cliente_id» no tiene índice." in found
    assert not any("tienda_id" in w for w in found)  # marcada con «índice»
    assert "«CLIENTES» tiene columnas numeradas: telefono1, telefono2." in found
    assert "Una relación nombra la tabla «TIENDAS», que no está descrita." in found


SQL = """-- esquema
CREATE TABLE IF NOT EXISTS conversations (id INTEGER PRIMARY KEY, title TEXT NOT NULL);
CREATE TABLE messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  conversation_id INTEGER NOT NULL REFERENCES conversations(id),
  content TEXT
);
CREATE TABLE descriptions (root TEXT, path TEXT, PRIMARY KEY (root, path));
CREATE TABLE logs (msg TEXT, FOREIGN KEY (msg) REFERENCES messages(id));
CREATE INDEX idx_logs ON logs(msg);
"""


def test_el_sql_se_lee_y_se_dibuja():
    model = parse_sql(SQL, "db/esquema.sql")
    assert [t.name for t in model.tables] == ["conversations", "messages", "descriptions", "logs"]
    assert [c.name for c in model.table("descriptions").primary_key()] == ["root", "path"]
    assert {(l.left, l.right) for l in model.links} == {("conversations", "messages"), ("messages", "logs")}
    code = model.to_mermaid()
    assert "conversations ||--o{ messages : conversation_id" in code and 'TEXT msg FK "índice"' in code
    found = whats(data_checks(model))
    assert sorted(found) == ["La clave foránea «messages.conversation_id» no tiene índice (en `db/esquema.sql`).",
                             "La tabla «logs» no tiene clave primaria (en `db/esquema.sql`)."]


def test_la_vista_de_datos_enseña_el_codigo_y_sus_avisos():
    views = {v.key: v for v in design_views(None, "## Datos\n\n```mermaid\n" + ER + "```\n", {"db/esquema.sql": SQL})}
    assert "**En el código** (`db/esquema.sql`)" in views["datos"].body
    assert any("(en `db/esquema.sql`)" in c.what for c in views["datos"].checks)
    assert any("PEDIDOS" in c.what for c in views["datos"].checks)


def test_el_diseño_de_grasp_no_tiene_avisos_de_datos():
    with open(ROOT / "DISEÑO.md", encoding="utf-8") as f:
        views = {v.key: v for v in design_views(None, f.read())}
    assert views["datos"].checks == ()
    assert views["fichas"].checks == views["clases"].checks
    parsed = Design.parse(open(ROOT / "DISEÑO.md", encoding="utf-8").read())
    assert len(design_checks(parsed.cards, parsed.relations)) == len(views["fichas"].checks)
