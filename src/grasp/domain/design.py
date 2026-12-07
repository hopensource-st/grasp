"""El diseño de un proyecto (DISEÑO.md) como tipos: fichas de clase, relaciones y diagramas.

Se lee y se vuelve a escribir sin perder nada: lo que no se reconoce (secciones, párrafos, otras tablas) se guarda
tal cual, y cada ficha o tabla recuerda su texto original. Solo lo que cambia el editor se reescribe, con sus
campos en orden fijo. Así la persona puede editar DISEÑO.md a mano y el editor también, sin pisarse.

Una ficha es un «### Nombre» con, al menos, su responsabilidad:

    ### Contacto
    - Rol: dominio
    - Responsabilidad: guarda los datos de una persona y comprueba que son válidos.
    - Atributos: nombre (texto), teléfono (texto)
    - Métodos: validar(): falla si el teléfono no tiene 9 cifras, nombre_completo(): texto
    - Colabora con: nadie
    - Invariantes: el nombre nunca está vacío.

Las relaciones van en una tabla que empieza por «| Desde | Relación | Hacia | Multiplicidad |», con filas como
«| Agenda | contiene | Contacto | 1 a * |» (una agenda contiene muchos contactos).
"""
import re
import unicodedata
from dataclasses import dataclass, field, replace

RELATION_KINDS = ("usa", "tiene", "contiene", "hereda de", "implementa")
RELATIONS_COLUMNS = "| Desde | Relación | Hacia | Multiplicidad |\n|---|---|---|---|\n"
CARDS_SECTION = "## Fichas de clase\n\n"
RELATIONS_SECTION = "## Relaciones\n\n"

HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*$")
FENCE = re.compile(r"^[ \t]*(```|~~~)")
FIELD = re.compile(r"^[-*][ \t]+\**(?P<key>[^:*]+?)\**[ \t]*:[ \t]*(?P<value>.*?)[ \t]*$")
SUB_ITEM = re.compile(r"^[ \t]+[-*][ \t]+(?P<value>.*?)[ \t]*$")
METHOD = re.compile(r"[\w$]+\(")
MULTIPLICITY_END = re.compile(r"^(?:\*|\d+|(\d+)\.\.(\d+|\*))$")
SECTION = re.compile(r"^##[ \t]+(.+?)[ \t]*\r?$", re.M)  # con \r?: en Windows las líneas acaban en \r\n
MERMAID = re.compile(r"^[ \t]*```mermaid[ \t]*\r?\n(?P<code>.*?)^[ \t]*```", re.M | re.S)
NOBODY = {"nadie", "ninguno", "ninguna", "-", ""}
FIELDS = (("rol", "role"), ("respons", "responsibility"), ("atribut", "attributes"), ("metod", "methods"),
          ("colabora", "collaborators"), ("invariant", "invariants"), ("nota", "notes"))
LISTS = ("attributes", "methods", "collaborators")


class DesignError(ValueError):
    """Una operación del editor que rompería el diseño. El mensaje explica por qué, para la persona."""


def _plain(text: str) -> str:
    """Sin tildes, sin mayúsculas y sin espacios de sobra: «Relación» → «relacion»."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(ascii_text.lower().split())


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
    return [p.strip() for p in parts + [current] if p.strip()]


def _methods(text: str) -> tuple[str, ...]:
    """Cada método empieza por «nombre(»; una coma dentro de la descripción no parte el método."""
    methods: list[str] = []
    for part in _split_top(text):
        if methods and not METHOD.match(part):
            methods[-1] += ", " + part
        else:
            methods.append(part)
    return tuple(methods)


@dataclass(frozen=True)
class Card:
    """Una ficha de clase. `source` es su texto tal como estaba en el documento (None si la ha cambiado el editor)."""
    name: str
    role: str = ""
    responsibility: str = ""
    attributes: tuple[str, ...] = ()
    methods: tuple[str, ...] = ()
    collaborators: tuple[str, ...] = ()
    invariants: str = ""
    notes: str = ""
    source: str | None = field(default=None, compare=False, repr=False)

    def render(self) -> str:
        if self.source is not None:
            return self.source
        lines = [f"### {self.name}"]
        for label, value in (("Rol", self.role), ("Responsabilidad", self.responsibility),
                             ("Atributos", ", ".join(self.attributes)), ("Métodos", ", ".join(self.methods)),
                             ("Colabora con", ", ".join(self.collaborators) or "nadie"),
                             ("Invariantes", self.invariants), ("Notas", self.notes)):
            if value:
                lines.append(f"- {label}: {value}")
        return "\n".join(lines) + "\n"


def _parse_card(source: str) -> Card | None:
    """La ficha de un bloque «### Nombre ...», o None si no lo es (no tiene responsabilidad)."""
    lines = source.splitlines()
    name = re.sub(r"[`*]|\(.*?\)", "", HEADING.match(lines[0])[2]).strip()
    values: dict[str, str] = {}
    free: list[str] = []
    last = None
    for line in lines[1:]:
        if not line.strip():
            continue
        m, sub = FIELD.match(line), SUB_ITEM.match(line)
        key = next((attr for prefix, attr in FIELDS if _plain(m["key"]).startswith(prefix)), None) if m else None
        if key:
            values[key], last = m["value"], key
        elif sub and last in LISTS:  # «- Métodos:» con un método por línea debajo
            values[last] = ", ".join(v for v in (values[last], sub["value"]) if v)
        else:
            free.append(line.strip())  # texto libre o un campo que no es de la ficha: se conserva como nota
            last = None
    if not name or not values.get("responsibility"):
        return None
    lists = {k: values.get(k, "").rstrip(".") for k in LISTS}
    collaborators = () if _plain(lists["collaborators"]) in NOBODY else tuple(_split_top(lists["collaborators"]))
    return Card(name, values.get("role", ""), values["responsibility"], tuple(_split_top(lists["attributes"])),
                _methods(lists["methods"]), collaborators, values.get("invariants", ""),
                " ".join(n for n in [values.get("notes", "")] + free if n), source)


def multiplicity_problem(text: str) -> str | None:
    """Por qué no vale una multiplicidad como «1 a *», o None si vale (vacía también vale: no se dice)."""
    if not text.strip():
        return None
    ends = re.split(r"[ \t]+a[ \t]+", text.strip())
    valid = len(ends) == 2 and all(
        (m := MULTIPLICITY_END.match(end)) and not (m[1] and m[2] != "*" and int(m[1]) > int(m[2])) for end in ends)
    if valid:
        return None
    return (f"La multiplicidad «{text}» no se entiende. Escribe los dos extremos, como «1 a *» o «0..1 a 1..*»; "
            "cada extremo es 1, 0..1, *, 1..* o n..m (con n menor o igual que m).")


@dataclass(frozen=True)
class Relation:
    """«origin kind target»: Agenda contiene Contacto, con multiplicidad «1 a *»."""
    origin: str
    kind: str
    target: str
    multiplicity: str = ""


@dataclass(frozen=True)
class RelationTable:
    relations: tuple[Relation, ...]
    source: str | None = field(default=None, compare=False, repr=False)

    def render(self) -> str:
        if self.source is not None:
            return self.source
        return RELATIONS_COLUMNS + "".join(f"| {r.origin} | {r.kind} | {r.target} | {r.multiplicity} |\n"
                                          for r in self.relations)


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _is_relations_header(line: str) -> bool:
    return line.lstrip().startswith("|") and [_plain(c) for c in _cells(line)][:3] == ["desde", "relacion", "hacia"]


def _parse_relations(rows: list[str]) -> tuple[Relation, ...]:
    relations = []
    for row in rows[1:]:
        cells = _cells(row) + ["", "", "", ""]
        if set("".join(cells[:4])) <= set("-: "):  # la fila |---|---|
            continue
        relations.append(Relation(cells[0], _plain(cells[1]), cells[2], cells[3]))
    return tuple(relations)


@dataclass(frozen=True)
class Raw:
    """Texto que no es ni ficha ni tabla de relaciones: se devuelve tal cual."""
    text: str

    def render(self) -> str:
        return self.text


@dataclass(frozen=True)
class Diagram:
    section: str  # el «## ...» donde está
    kind: str     # la primera palabra: classDiagram, sequenceDiagram, erDiagram, flowchart...
    code: str


Block = Card | RelationTable | Raw


@dataclass(frozen=True)
class Design:
    blocks: tuple[Block, ...] = ()
    newline: str = "\n"  # el del documento: lo que reescribe el editor usa el mismo

    @classmethod
    def parse(cls, text: str) -> "Design":
        lines = text.splitlines(keepends=True)
        blocks: list[Block] = []
        raw: list[str] = []

        def flush():
            if raw:
                blocks.append(Raw("".join(raw)))
                raw.clear()

        i, in_fence = 0, False
        while i < len(lines):
            line = lines[i]
            heading = None if in_fence else HEADING.match(line.rstrip("\r\n"))
            if heading and len(heading[1]) == 3:
                # la ficha llega hasta el siguiente título, bloque de código o tabla: eso no se aplasta en «Notas»
                end = i + 1
                while end < len(lines) and not (HEADING.match(lines[end]) or FENCE.match(lines[end])
                                                or lines[end].lstrip().startswith("|")):
                    end += 1
                while end > i + 1 and not lines[end - 1].strip():  # las líneas en blanco del final, fuera
                    end -= 1
                card = _parse_card("".join(lines[i:end]))
                if card:
                    flush()
                    blocks.append(card)
                    i = end
                    continue
            if not in_fence and _is_relations_header(line):
                end = i
                while end < len(lines) and lines[end].lstrip().startswith("|"):
                    end += 1
                flush()
                blocks.append(RelationTable(_parse_relations(lines[i:end]), "".join(lines[i:end])))
                i = end
                continue
            in_fence ^= bool(FENCE.match(line))
            raw.append(line)
            i += 1
        flush()
        return cls(tuple(blocks), "\r\n" if "\r\n" in text else "\n")

    def render(self) -> str:
        # lo que ha reescrito el editor (source None) lleva los saltos de línea del documento
        return "".join(b.render().replace("\n", self.newline) if getattr(b, "source", "") is None else b.render()
                       for b in self.blocks)

    @property
    def cards(self) -> tuple[Card, ...]:
        return tuple(b for b in self.blocks if isinstance(b, Card))

    def card(self, name: str) -> Card | None:
        return next((c for c in self.cards if _plain(c.name) == _plain(name)), None)

    @property
    def relations(self) -> tuple[Relation, ...]:
        table = self._table()
        return table.relations if table else ()

    @property
    def diagrams(self) -> list[Diagram]:
        found, section = [], ""
        for block in self.blocks:
            if not isinstance(block, Raw):
                continue
            events = sorted([(m.start(), "section", m[1]) for m in SECTION.finditer(block.text)]
                            + [(m.start(), "diagram", m["code"]) for m in MERMAID.finditer(block.text)])
            for _, what, value in events:
                if what == "section":
                    section = value
                elif value.split():
                    found.append(Diagram(section, value.split()[0], value.replace("\r\n", "\n")))
        return found

    def problems(self) -> list[str]:
        """Lo que no cumple las reglas del diseño, escrito a mano (el editor no deja llegar aquí)."""
        out, seen = [], set()
        for c in self.cards:
            if _plain(c.name) in seen:
                out.append(f"Hay dos fichas «{c.name}»: cada ficha tiene un nombre único.")
            seen.add(_plain(c.name))
        for r in self.relations:
            try:
                self._check_relation(r)
            except DesignError as e:
                out.append(str(e))
        return out

    # --- operaciones del editor: devuelven un diseño nuevo o DesignError con el motivo ---

    def with_card(self, card: Card, old_name: str | None = None) -> "Design":
        """Añade la ficha o cambia la que se llama así (u `old_name`, si se renombra)."""
        name = card.name.strip()
        if not name:
            raise DesignError("La ficha necesita un nombre.")
        if not card.responsibility.strip():
            raise DesignError(f"La ficha «{name}» necesita una responsabilidad: su único trabajo, en una frase.")
        existing = self.card(old_name or name)
        if old_name and not existing:
            raise DesignError(f"No hay ninguna ficha «{old_name}».")
        if old_name and _plain(old_name) != _plain(name) and self.card(name):
            raise DesignError(f"Ya hay una ficha «{name}»: cada ficha tiene un nombre único.")
        new = replace(card, name=name, source=None)
        if not existing:
            return self._add_card(new)
        design = replace(self, blocks=tuple(new if b is existing else b for b in self.blocks))
        if existing.name != name:  # renombrar: las relaciones siguen apuntando a la ficha
            rename = lambda n: name if _plain(n) == _plain(existing.name) else n  # noqa: E731
            design = design._with_relations(tuple(replace(r, origin=rename(r.origin), target=rename(r.target))
                                                  for r in design.relations))
        return design

    def without_card(self, name: str) -> "Design":
        card = self.card(name)
        if not card:
            raise DesignError(f"No hay ninguna ficha «{name}».")
        used = [r for r in self.relations if _plain(name) in (_plain(r.origin), _plain(r.target))]
        if used:
            raise DesignError(f"«{card.name}» aparece en {len(used)} relación(es): quítalas antes de borrar la ficha.")
        return replace(self, blocks=tuple(b for b in self.blocks if b is not card))

    def with_relation(self, relation: Relation) -> "Design":
        relation = replace(relation, kind=_plain(relation.kind), multiplicity=relation.multiplicity.strip())
        self._check_relation(relation)
        if relation in self.relations:
            raise DesignError("Esa relación ya está en el diseño.")
        return self._with_relations(self.relations + (relation,))

    def without_relation(self, relation: Relation) -> "Design":
        if relation not in self.relations:
            raise DesignError("Esa relación no está en el diseño.")
        return self._with_relations(tuple(r for r in self.relations if r != relation))

    def taking_cards(self, note: str) -> tuple["Design", tuple[Card, ...], tuple[Relation, ...]]:
        """Saca las fichas y las relaciones (para llevarlas a otro documento): (lo que queda, fichas, relaciones).
        Donde estaba la primera ficha queda `note`, para que quien lea el documento sepa adónde han ido."""
        moving = {id(b) for b in self.blocks if isinstance(b, (Card, RelationTable))}
        if not moving:
            return self, (), ()
        first = next(i for i, b in enumerate(self.blocks) if id(b) in moving)
        kept = tuple(self._raw(note + "\n") if i == first else b for i, b in enumerate(self.blocks)
                     if i == first or id(b) not in moving)
        return replace(self, blocks=kept), self.cards, self.relations

    def with_moved(self, cards: tuple[Card, ...], relations: tuple[Relation, ...]) -> "Design":
        """Añade fichas y relaciones que vienen de otro documento. Las fichas conservan su texto tal cual; una
        relación que ya estaba no se repite. No comprueba nada: lo escrito a mano que no cumpla sale en problems()."""
        design = self
        for card in cards:
            text = card.source.replace("\r\n", "\n").replace("\n", self.newline) if card.source is not None else None
            design = design._add_card(replace(card, source=text))
        return design._with_relations(design.relations + tuple(r for r in relations if r not in design.relations))

    # --- piezas internas ---

    def _add_card(self, card: Card) -> "Design":
        """La ficha, detrás de la última que haya, o en una sección «## Fichas de clase» nueva al final."""
        cards = [i for i, b in enumerate(self.blocks) if isinstance(b, Card)]
        if cards:
            at = cards[-1] + 1
            return replace(self, blocks=self.blocks[:at] + (self._raw("\n"), card) + self.blocks[at:])
        return replace(self, blocks=self.blocks + (self._raw(self._gap() + CARDS_SECTION), card))

    def _check_relation(self, r: Relation) -> None:
        for name in (r.origin, r.target):
            if not self.card(name):
                raise DesignError(f"No hay ninguna ficha «{name}»: una relación une dos fichas que existen. "
                                  "Crea antes su ficha o revisa cómo está escrito el nombre.")
        if r.kind not in RELATION_KINDS:
            raise DesignError(f"«{r.kind}» no es un tipo de relación. Usa uno de estos: {', '.join(RELATION_KINDS)}.")
        problem = multiplicity_problem(r.multiplicity)
        if problem:
            raise DesignError(problem)

    def _table(self) -> RelationTable | None:
        return next((b for b in self.blocks if isinstance(b, RelationTable)), None)

    def _with_relations(self, relations: tuple[Relation, ...]) -> "Design":
        table = self._table()
        if table and table.relations == relations:
            return self
        new = RelationTable(relations)
        if table:
            return replace(self, blocks=tuple(new if b is table else b for b in self.blocks))
        return replace(self, blocks=self.blocks + (self._raw(self._gap() + RELATIONS_SECTION), new))

    def _raw(self, text: str) -> Raw:
        """Texto nuevo que añade el editor, con los saltos de línea del documento."""
        return Raw(text.replace("\n", self.newline))

    def _gap(self) -> str:
        """Lo que hay que añadir al final del documento para empezar una sección nueva tras una línea en blanco."""
        text = self.render()
        return "" if not text else "\n" if text.endswith("\n") else "\n\n"
