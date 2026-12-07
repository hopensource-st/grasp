"""«Ver diseño»: el diseño dibujado y explicado, SIN IA. Nueve vistas, cada una con su «cómo se lee».

- Fichas y clases salen de las fichas y de la tabla de relaciones (domain/design.py): al ser cálculo, el dibujo
  siempre coincide con lo escrito.
- Secuencia, estados, entidad-relación y sistema son los diagramas Mermaid que ya están en el documento.
- API es la tabla de la sección de contratos.

Una vista vacía no se esconde: dice en qué parte del proceso se rellena, para que se vea qué falta.
"""
import re
from dataclasses import dataclass

from grasp.domain.data_model import parse_er, parse_sql
from grasp.domain.decisions import accepted_checks, check_key, parse_decisions
from grasp.domain.design import Card, Design, Relation
from grasp.domain.design_process import plain
from grasp.logic.design_checks import Check, data_checks, design_checks
from grasp.logic.document_context import split_sections

DESIGN_SOURCE = "DISEÑO.md"

ROLE_ORDER = ("dominio", "logica", "frontera", "efectos")
ROLE_NAMES = {"dominio": "Dominio", "logica": "Logica", "frontera": "Frontera", "efectos": "Efectos"}
UNSAFE = re.compile(r"[{}<>\"~;#`]")

# Relación de Grasp → flecha de Mermaid. El rombo y el triángulo van en el lado del todo o del padre.
ARROWS = {"usa": "-->", "tiene": "o--", "contiene": "*--", "hereda de": "<|--", "implementa": "<|.."}


@dataclass(frozen=True)
class View:
    key: str
    title: str
    body: str   # Markdown (con bloques ```mermaid), o "" si aún no hay nada
    how: str    # cómo se lee
    empty: str  # qué hacer para que aparezca, si está vacía
    checks: tuple[Check, ...] = ()  # avisos de lo que se ve en esta vista (logic/design_checks.py)
    accepted: tuple[Check, ...] = ()  # los que la persona ha aceptado con un motivo (en las decisiones)

    def as_dict(self) -> dict:
        return {"key": self.key, "title": self.title, "body": self.body, "how": self.how, "empty": self.empty,
                "checks": [c.as_dict() for c in self.checks], "accepted": [c.as_dict() for c in self.accepted]}


def _id(name: str) -> str:
    """Nombre válido para Mermaid: las tildes valen en clases (comprobado), los espacios y símbolos no."""
    return re.sub(r"[^\w]+", "_", name, flags=re.UNICODE).strip("_") or "Clase"


def _member(text: str, method: bool) -> str:
    """Un atributo o la firma de un método, sin los caracteres que Mermaid interpreta.
    «validar(): falla si...» → «validar()»; «nombre (texto)» → «nombre: texto»."""
    if method:
        text = text[:text.index(")") + 1] if ")" in text else text
    else:
        text = re.sub(r"^([\w$]+)[ \t]*\(([^)]*)\)$", r"\1: \2", text.strip())
    return UNSAFE.sub("", text).strip()


def _role(card: Card) -> str:
    """El rol de la ficha, sin tildes y en minúsculas: «efectos (contrato)» → «efectos». "" si no tiene."""
    words = re.findall(r"\w+", plain(card.role))
    return words[0] if words else ""


def class_diagram(cards: tuple[Card, ...], relations: tuple[Relation, ...]) -> str:
    """El diagrama de clases UML: clases agrupadas por rol, con sus atributos y métodos, y sus relaciones.
    Un «Colabora con» sin relación en la tabla se dibuja como «usa»: así ninguna dependencia queda escondida."""
    ids = {plain(c.name): _id(c.name) for c in cards}
    lines = ["```mermaid", "classDiagram"]
    others = sorted({_role(c) for c in cards} - set(ROLE_ORDER) - {""})  # roles propios, después de los del manual
    for role in ROLE_ORDER + tuple(others) + ("",):
        members = [c for c in cards if _role(c) == role]
        if not members:
            continue
        indent = "    " if role else "  "
        if role:  # el nombre del grupo, sin tildes: Mermaid no las admite ahí
            lines.append(f"  namespace {ROLE_NAMES.get(role, _id(role).capitalize())} {{")
        for c in members:
            body = [_member(a, False) for a in c.attributes] + [_member(m, True) for m in c.methods]
            body = [b for b in body if b]
            if body:
                lines += [f"{indent}class {ids[plain(c.name)]} {{"] + [f"{indent}  {b}" for b in body] + [f"{indent}}}"]
            else:
                lines.append(f"{indent}class {ids[plain(c.name)]}")
        if role:
            lines.append("  }")
    linked = set()
    for r in relations:
        a, b = ids.get(plain(r.origin)), ids.get(plain(r.target))
        if not (a and b and r.kind in ARROWS):
            continue  # una relación con una ficha que no existe sale en los avisos, no en el dibujo
        linked |= {(a, b), (b, a)}
        ends = [e.strip() for e in re.split(r"[ \t]+a[ \t]+", r.multiplicity)] if r.multiplicity.strip() else []
        if r.kind in ("hereda de", "implementa"):  # el padre o la interfaz, a la izquierda (lado del triángulo)
            lines.append(f"  {b} {ARROWS[r.kind]} {a}")
        elif len(ends) == 2:
            lines.append(f'  {a} "{ends[0]}" {ARROWS[r.kind]} "{ends[1]}" {b} : {r.kind}')
        else:
            lines.append(f"  {a} {ARROWS[r.kind]} {b} : {r.kind}")
    for c in cards:
        for other in c.collaborators:
            a, b = ids[plain(c.name)], ids.get(plain(other))
            if b and (a, b) not in linked and a != b:
                lines.append(f"  {a} --> {b} : usa")
                linked |= {(a, b), (b, a)}
    return "\n".join(lines + ["```"])


def _cards_markdown(cards: tuple[Card, ...]) -> str:
    out = []
    for c in cards:
        out.append(f"### {c.name}" + (f" ({c.role})" if c.role else ""))
        out.append(f"- **Responsabilidad** (su único trabajo): {c.responsibility}")
        if c.attributes:
            out.append(f"- **Atributos** (lo que sabe): {', '.join(c.attributes)}")
        if c.methods:
            out.append("- **Métodos** (lo que sabe hacer):")
            out += [f"  - `{m[:m.index(')') + 1]}`{m[m.index(')') + 1:]}" if ")" in m else f"  - {m}" for m in c.methods]
        out.append(f"- **Colabora con** (a quién necesita): {', '.join(c.collaborators) or 'nadie'}")
        if c.invariants:
            out.append(f"- **Invariantes** (lo que siempre es verdad): {c.invariants}")
        if c.notes:
            out.append(f"- **Notas:** {c.notes}")
        out.append("")
    return "\n".join(out).strip()


def _blocks(design: Design, *kinds: str) -> str:
    """Los diagramas Mermaid de esos tipos, cada uno con el título de su sección."""
    found = [d for d in design.diagrams if d.kind in kinds]
    return "\n\n".join(f"**{d.section}**\n\n```mermaid\n{d.code.rstrip()}\n```" if d.section else
                       f"```mermaid\n{d.code.rstrip()}\n```" for d in found)


def _section(document: str, *starts: str) -> str:
    """El texto de la primera sección «## ...» que empieza así (sin el título), o ""."""
    _, sections = split_sections(document)
    return next((text.split("\n", 1)[1].strip() if "\n" in text else "" for heading, text in sections
                 if plain(heading).startswith(starts)), "")


HOW_CARDS = """\
**Cómo se lee:** cada ficha es una clase contada en palabras. La **responsabilidad** es su único trabajo: si para \
contarlo hace falta un «y», seguramente son dos clases. Los **atributos** son lo que sabe; los **métodos**, lo que \
sabe hacer; **colabora con**, a quién necesita. Los **invariantes** son lo que siempre tiene que ser verdad (el \
nombre nunca está vacío): la clase se encarga de que no se rompan."""

HOW_CLASSES = """\
**Cómo se lee:**
- Cada caja es una **clase**: arriba su nombre, después sus atributos y sus métodos (los que llevan `()`).
- Los recuadros con nombre son los **roles**: Dominio (los conceptos y sus reglas), Logica (decide), Frontera \
(habla con la persona o con otros sistemas) y Efectos (toca el disco, la red o la base de datos).
- **A → B** (usa): A necesita a B. Si B cambia, A puede romperse; por eso las flechas entre roles van siempre \
hacia dentro, hacia el dominio.
- **Rombo blanco** (tiene): B forma parte de A, pero puede existir sin A. **Rombo negro** (contiene): B no existe \
sin A; si se borra A, se borra B.
- **Triángulo blanco**: herencia (línea continua, «hereda de») o interfaz que se implementa (línea discontinua). \
El triángulo apunta al padre.
- Los números en los extremos son la **multiplicidad**: «1» y «*» quieren decir «uno» y «muchos»."""

HOW_SEQUENCE = """\
**Cómo se lee:** cada columna es un objeto (participante) y el tiempo va **de arriba abajo**. Una flecha continua \
es un mensaje (una llamada a un método); una discontinua, la respuesta. Un recuadro **alt** son caminos \
alternativos: si pasa una cosa, el de arriba; si no, el de abajo. Sirve para ver quién hace cada paso y descubrir \
si a una clase le falta un método o le sobra trabajo."""

HOW_STATES = """\
**Cómo se lee:** cada caja es una **etapa** por la que pasa un objeto, y cada flecha, lo que le hace pasar a la \
siguiente (normalmente un método). El punto negro es donde empieza; el punto con círculo, donde termina. Lo que no \
tiene flecha **no puede pasar**: esas son las reglas que la clase tiene que proteger."""

HOW_ER = """\
**Cómo se lee:** cada caja es una **tabla** con sus columnas. **PK** es la clave primaria (identifica cada fila), \
**FK** una clave foránea (apunta a otra tabla) y **UK** un valor que no se puede repetir. Los símbolos de los \
extremos de cada línea dicen cuántos: `||` exactamente uno, `o|` cero o uno, `}o` cero o muchos, `}|` uno o \
muchos. Una FK sin índice obliga a recorrer la tabla entera cada vez que se busca por ella."""

HOW_SYSTEM = """\
**Cómo se lee:** cada caja es una pieza grande del sistema (la interfaz, un servicio, la base de datos) y cada \
flecha, quién llama a quién. Los cilindros son donde se guardan datos. Mirando las flechas se ve qué se rompe \
si una pieza falla y dónde puede formarse un cuello de botella."""

HOW_SCALE = """**Cómo se lee:** son cuentas de servilleta, no mediciones: sirven para saber **de qué orden** es la carga (¿diez peticiones por segundo o diez mil?), porque eso decide el diseño. Un día tiene 86.400 segundos; el pico, el momento de más uso, suele ser unas 10 veces la media. Las **lecturas** consultan datos y las **escrituras** los crean o cambian: solo las escrituras hacen crecer lo que se guarda."""

HOW_DECISIONS = """\
**Cómo se lee:** cada decisión es una convención que mantiene el proyecto coherente: cualquier cambio se comprueba \
contra ellas. El **motivo** dice por qué se eligió así, y **lo que cuesta**, qué se paga a cambio: toda decisión \
tiene un precio, y escribirlo obliga a pensarlo. Un **aviso aceptado** es una regla que se rompe a sabiendas, \
diciendo por qué: mientras esté aquí, ese aviso no vuelve a salir."""


def _decisions_markdown(text: str) -> str:
    out = []
    for d in parse_decisions(text):
        line = f"- **{d.title}:** {d.text}" if d.title else f"- {d.text}"
        line += f"\n  - *Motivo:* {d.reason}" if d.reason else ""
        line += f"\n  - *Cuesta:* {d.cost}" if d.cost else ""
        out.append(line)
    return "\n".join(out)


def _split(checks: list[Check], accepted: set[str]) -> tuple[tuple[Check, ...], tuple[Check, ...]]:
    """(los que siguen saliendo, los aceptados con un motivo)."""
    key = lambda c: check_key(c.what)  # noqa: E731
    return tuple(c for c in checks if key(c) not in accepted), tuple(c for c in checks if key(c) in accepted)


HOW_API = """\
**Cómo se lee:** cada fila es una operación que la aplicación ofrece hacia fuera: qué recibe, qué devuelve y qué \
errores puede dar. Es el **contrato**: mientras se cumpla, lo de dentro se puede cambiar sin que nadie lo note."""


def _data(parsed: Design, sql: dict[str, str]) -> tuple[str, list[Check]]:
    """La vista de datos: los diagramas entidad-relación del documento y, si el proyecto tiene .sql, lo que hay en
    el código, dibujado a partir de sus CREATE TABLE. A los dos se les aplican los mismos avisos."""
    parts, checks = [], []
    for d in parsed.diagrams:
        if d.kind == "erDiagram":
            checks += data_checks(parse_er(d.code, DESIGN_SOURCE))
    if diagrams := _blocks(parsed, "erDiagram"):
        parts.append(diagrams)
    for path, text in sorted(sql.items()):
        model = parse_sql(text, path)
        if model.tables:
            parts.append(f"**En el código** (`{path}`)\n\n```mermaid\n{model.to_mermaid()}\n```")
            checks += data_checks(model)
    return "\n\n".join(parts), checks


def design_views(requirements: str | None, design: str | None, sql: dict[str, str] | None = None) -> list[View]:
    """Las nueve vistas del diseño. Las fichas pueden estar en cualquiera de los dos documentos (proceso antiguo).
    sql: ruta → contenido de los .sql del proyecto, para dibujar y revisar la base de datos real."""
    text = (requirements or "") + "\n" + (design or "")
    parsed = Design.parse(text)
    cards = parsed.cards
    pseudocode = _section(text, "pseudocodigo")
    sequence = _blocks(parsed, "sequenceDiagram") or (f"**Pseudocódigo**\n\n{pseudocode}" if pseudocode else "")
    accepted = accepted_checks(design)
    checks, checks_accepted = _split(design_checks(cards, parsed.relations), accepted)
    data, data_found = _data(parsed, sql or {})
    data_checks_shown, data_accepted = _split(data_found, accepted)
    return [
        View("fichas", "Fichas", _cards_markdown(cards), HOW_CARDS,
             "Aún no hay fichas: llegan en la inmersión (parte 7 del proceso), o añádelas en el editor.", checks, checks_accepted),
        View("clases", "Clases", class_diagram(cards, parsed.relations) if cards else "", HOW_CLASSES,
             "El diagrama sale de las fichas y de la tabla de relaciones: cuando haya fichas, aparece solo.", checks, checks_accepted),
        View("secuencia", "Secuencia", sequence, HOW_SEQUENCE,
             "Aún no hay secuencias: llegan en la inmersión, después de las fichas y las relaciones."),
        View("estados", "Estados", _blocks(parsed, "stateDiagram", "stateDiagram-v2"), HOW_STATES,
             "Aún no hay diagramas de estados: en la inmersión se decide si alguna clase pasa por etapas."),
        View("datos", "Entidad-relación", data, HOW_ER,
             "Aún no hay modelo de datos: llega en la parte 6 del proceso (Datos).", data_checks_shown, data_accepted),
        View("sistema", "Sistema", _blocks(parsed, "flowchart", "graph"), HOW_SYSTEM,
             "Aún no hay diagrama del sistema: llega en la parte 5 (Arquitectura de alto nivel)."),
        View("api", "API", _section(text, "contratos", "api"), HOW_API,
             "Aún no hay contratos: llegan en la parte 4 del proceso."),
        View("escala", "Escala", _section(text, "escala"), HOW_SCALE,
             "Aún no hay sección «## Escala» (parte 3 del proceso): rellena la calculadora y guárdala."),
        View("decisiones", "Decisiones", _decisions_markdown(design or ""), HOW_DECISIONS,
             "Aún no hay decisiones: escribe las convenciones del proyecto, o acepta un aviso con su motivo."),
    ]
