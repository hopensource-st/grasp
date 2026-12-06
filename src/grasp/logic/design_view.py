"""«Ver diseño»: el diseño de REQUISITOS.md y DISEÑO.md dibujado y explicado, SIN IA.

Las fichas de clase (## Clases) se convierten en un diagrama de clases UML (Mermaid), agrupado por las capas
de ## Arquitectura, con una explicación de cómo se lee cada cosa. Debajo, el pseudocódigo y los recursos XML.
Al ser cálculo, el dibujo siempre coincide con lo escrito: si se cambia una ficha, cambia el diagrama.
Las mismas fichas sirven para avisar si el código crea clases que el diseño no tiene (undesigned_classes).
"""
import re
import unicodedata
from dataclasses import dataclass, field

from grasp.domain.process import ARQUITECTURA as ARCHITECTURE, FICHAS as CLASSES, Part as Stage, full_cycle, headings
from grasp.domain.process import RECURSOS_XML as XML_RESOURCES, SECUENCIA as PSEUDOCODE, plain as _plain

FIELD = re.compile(r"^[ \t]*[-*][ \t]+\**(?P<key>[^:*]+?)\**[ \t]*:[ \t]*(?P<value>.*)$")
METHOD = re.compile(r"\w+[ \t]*\([^)]*\)")
CLASS_IN_CODE = re.compile(r"^[ \t]*(?:[\w@]+[ \t]+)*(?:class|interface|object|record)[ \t]+([A-Za-z_]\w*)", re.M)
NOBODY = {"nadie", "ninguno", "ninguna", "-", ""}


@dataclass
class Card:
    name: str
    responsibility: str = ""
    attributes: list[str] = field(default_factory=list)
    methods: list[str] = field(default_factory=list)  # "validar(): falla si el email no tiene @"
    collaborators: str = ""


def section(document: str, stage: Stage) -> str | None:
    """Texto de la sección «## ...» de esa parte (sin el título), o None si no está."""
    lines = document.replace("\r\n", "\n").split("\n")
    start = next((i for i, l in enumerate(lines) if re.match(r"##[ \t]", l) and stage.done_in(headings(l))), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"##[ \t]", lines[i])), len(lines))
    return "\n".join(lines[start + 1:end]).strip()


def _split_top(text: str) -> list[str]:
    """Separa por comas que no estén dentro de paréntesis: «nombre (texto), email (texto)»."""
    parts, depth, current = [], 0, ""
    for ch in text:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += ch
    return [p.strip(" .") for p in parts + [current] if p.strip(" .")]


def parse_cards(document: str) -> list[Card]:
    text = section(document, CLASSES)
    if not text:
        return []
    cards = []
    for line in text.split("\n"):
        title = re.match(r"###[ \t]+(.+?)[ \t]*$", line)
        if title:
            cards.append(Card(re.sub(r"[`*]|\(.*\)", "", title[1]).strip()))
            continue
        m = FIELD.match(line)
        if not (m and cards):
            continue
        key, value = _plain(m["key"]), m["value"].strip(" *")
        card = cards[-1]
        if key.startswith("respons"):
            card.responsibility = value
        elif key.startswith("atribut"):
            card.attributes = [] if _plain(value) in NOBODY else _split_top(value)
        elif key.startswith("metod"):
            starts = [x.start() for x in METHOD.finditer(value)]  # cada método empieza por «nombre(»
            card.methods = [value[a:b].strip(" ,;.") for a, b in zip(starts, starts[1:] + [len(value)])]
        elif key.startswith("colabora"):
            card.collaborators = value
    return [c for c in cards if c.name]


def parse_layers(document: str) -> dict[str, str]:
    """Clase → capa, de las líneas «- Modelo: Contacto, Agenda» de ## Arquitectura."""
    layers = {}
    for line in (section(document, ARCHITECTURE) or "").split("\n"):
        m = FIELD.match(line)
        if m:
            for name in re.findall(r"[A-Za-z_]\w*", m["value"]):
                layers.setdefault(name, m["key"].strip())
    return layers


def _id(text: str) -> str:
    """Nombre válido para Mermaid: sin tildes ni espacios."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\W+", "_", plain).strip("_") or "Clase"


def _member(text: str) -> str:
    """«nombre (texto)» → «nombre: texto»; sin los caracteres que Mermaid interpreta."""
    text = re.sub(r"^(\w+)[ \t]*\(([^)]*)\)$", r"\1: \2", text.strip())
    return re.sub(r"[{}<>\"~;#]", "", text)


def class_diagram(cards: list[Card], layers: dict[str, str]) -> str:
    ids = {c.name: _id(c.name) for c in cards}
    lines = ["```mermaid", "classDiagram"]
    groups: dict[str, list[Card]] = {}
    for c in cards:
        groups.setdefault(layers.get(c.name, ""), []).append(c)
    for layer, members in groups.items():
        indent = "  "
        if layer:
            lines.append(f"  namespace {_id(layer)} {{")
            indent = "    "
        lines += [f"{indent}class {ids[c.name]}" for c in members]
        if layer:
            lines.append("  }")
    for c in cards:
        lines += [f"  {ids[c.name]} : {_member(a)}" for a in c.attributes]
        lines += [f"  {ids[c.name]} : {_member(m.split(':')[0])}" for m in c.methods]
    for c in cards:
        for other in cards:
            if other is not c and re.search(rf"\b{re.escape(other.name)}\b", c.collaborators):
                lines.append(f"  {ids[c.name]} --> {ids[other.name]} : usa")
    return "\n".join(lines + ["```"])


HOW_TO_READ_CLASSES = """\
**Cómo se lee:**
- Cada caja es una **clase**. Arriba, su nombre; después, sus **atributos** (lo que sabe: sus datos) y sus \
**métodos** (lo que sabe hacer), que llevan `()`.
- Una flecha **A → B** quiere decir que **A usa a B**: le pide algo. Si A cambia, B no se entera; si B cambia, A \
puede romperse. Por eso las flechas entre capas van siempre en el mismo sentido.
- Los recuadros con nombre son las **capas** de la arquitectura: cada clase vive en una."""

HOW_TO_READ_PSEUDOCODE = """\
**Cómo se lee:** cada línea es un paso, en el orden en que ocurre. `Clase.metodo(...)` dice quién lo hace; \
`<-` guarda un resultado para usarlo después; lo que va con sangría ocurre dentro del paso de arriba. \
`// SEGURIDAD` marca dónde se protege algo y `// COSTE`, lo que puede ir lento."""


def render_design(document: str, xml: bool = False) -> str:
    """El diseño en Markdown, con el diagrama y las explicaciones. Función pura."""
    title = re.search(r"^#[ \t]+(.+)$", document, re.M)
    found = headings(document)
    pending = [s.heading for s in full_cycle(xml)[:-1] if not s.done_in(found)]
    out = [f"# Diseño: {title[1].strip() if title else 'la aplicación'}", "",
           "Dibujado por Grasp a partir de `REQUISITOS.md` y `DISEÑO.md`, sin IA: si cambias una ficha, cambia el dibujo.", ""]

    cards = parse_cards(document)
    if cards:
        layers = parse_layers(document)
        out += ["## Diagrama de clases", "", class_diagram(cards, layers), "", HOW_TO_READ_CLASSES, "",
                "## Fichas de clase", ""]
        for c in cards:
            out.append(f"### {c.name}" + (f" ({layers[c.name]})" if c.name in layers else ""))
            out.append(f"- **Responsabilidad** (su único trabajo): {c.responsibility or 'sin escribir'}")
            if c.attributes:
                out.append(f"- **Atributos** (lo que sabe): {', '.join(c.attributes)}")
            if c.methods:
                out.append("- **Métodos** (lo que sabe hacer):")
                out += [f"  - `{m.split(':')[0].strip()}`" + (f": {m.split(':', 1)[1].strip()}" if ":" in m else "")
                        for m in c.methods]
            out += [f"- **Colabora con** (a quién usa): {c.collaborators or 'nadie'}", ""]
    architecture = section(document, ARCHITECTURE)
    if architecture:
        out += ["## Capas", "", architecture, ""]
    pseudocode = section(document, PSEUDOCODE)
    if pseudocode:
        out += ["## Pseudocódigo de los casos de uso", "", HOW_TO_READ_PSEUDOCODE, "", pseudocode, ""]
    resources = section(document, XML_RESOURCES) if xml else None
    if resources:
        out += ["## Recursos XML", "", "Qué XML necesita la app, **dónde** va cada uno y **cuándo** se crea.", "",
                resources, ""]
    if not (cards or architecture or pseudocode):
        out += ["Todavía no hay diseño: empieza por las fichas de clase cuando terminéis los requisitos.", ""]
    if pending:
        out += ["## Pendiente", "", "Partes que aún no están en `REQUISITOS.md` ni en `DISEÑO.md`: " + ", ".join(pending) + ".", ""]
    return "\n".join(out)


def undesigned_classes(design: str, old: str | None, new: str) -> list[str]:
    """Clases que el cambio crea y que no tienen ficha en el diseño. [] si el diseño no tiene fichas."""
    designed = {_plain(c.name) for c in parse_cards(design)}
    if not designed:
        return []
    before = set(CLASS_IN_CODE.findall(old or ""))
    return [name for name in CLASS_IN_CODE.findall(new)
            if name not in before and not name.startswith("Test") and _plain(name) not in designed]
