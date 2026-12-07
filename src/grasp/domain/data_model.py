"""El modelo de datos como tipos: tablas, columnas y relaciones. Se lee de un diagrama entidad-relación de Mermaid
(`erDiagram`, el que se escribe en DISEÑO.md) o de los CREATE TABLE de un archivo .sql, y se puede dibujar otra vez
como `erDiagram`. Así se comparan el diseño y la base de datos real con las mismas comprobaciones.

Mermaid no tiene índices: en el diagrama, una columna con índice lleva la palabra «índice» en su comentario
(`INTEGER conversation_id FK "NOT NULL, índice"`).
"""
import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Column:
    name: str
    type: str = ""
    keys: frozenset[str] = frozenset()  # PK, FK, UK
    indexed: bool = False                # tiene índice propio (además del de PK o UK)
    comment: str = ""


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple[Column, ...] = ()

    def primary_key(self) -> tuple[Column, ...]:
        return tuple(c for c in self.columns if "PK" in c.keys)


@dataclass(frozen=True)
class Link:
    left: str
    right: str
    cardinality: str = "||--o{"  # la de Mermaid: «||--o{» es uno a muchos
    label: str = ""


@dataclass(frozen=True)
class DataModel:
    tables: tuple[Table, ...] = ()
    links: tuple[Link, ...] = ()
    source: str = ""  # de dónde sale: «DISEÑO.md» o la ruta del .sql

    def table(self, name: str) -> Table | None:
        return next((t for t in self.tables if t.name.lower() == name.lower()), None)

    def to_mermaid(self) -> str:
        lines = ["erDiagram"]
        lines += [f"  {_entity(l.left)} {l.cardinality} {_entity(l.right)} : {_label(l.label)}" for l in self.links]
        for t in self.tables:
            lines.append(f"  {_entity(t.name)} {{")
            for c in t.columns:
                keys = ", ".join(k for k in ("PK", "FK", "UK") if k in c.keys)
                comment = ", ".join(x for x in (c.comment, "índice" if c.indexed and not _mentions_index(c.comment) else "") if x)
                lines.append("    " + " ".join(x for x in (_word(c.type) or "TEXT", _word(c.name), keys,
                                                           f'"{comment}"' if comment else "") if x))
            lines.append("  }")
        return "\n".join(lines)


def _ascii(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def _word(text: str) -> str:
    """Tipos y nombres de columna para Mermaid: sin tildes ni espacios (no los admite ahí)."""
    return re.sub(r"[^\w]+", "_", _ascii(text)).strip("_")


def _entity(name: str) -> str:
    """Las entidades con tilde o espacios van entre comillas (comprobado en Mermaid 11.4.1)."""
    return name if re.fullmatch(r"[A-Za-z_][\w-]*", name) else '"' + name.replace('"', "") + '"'


def _label(text: str) -> str:
    return text if re.fullmatch(r"[\w]+", text or "") else '"' + (text or "").replace('"', "") + '"'


def _mentions_index(text: str) -> bool:
    return bool(re.search(r"\b(indice|index|indexada|indexado)\b", _ascii(text).lower()))


# --- erDiagram de Mermaid ---

ER_LINK = re.compile(r'^\s*("[^"]+"|[\w-]+)\s+([|}o][|o]?(?:--|\.\.)[|o{][|o{]?)\s+("[^"]+"|[\w-]+)\s*:\s*(.+?)\s*$')
ER_OPEN = re.compile(r'^\s*("[^"]+"|[\w-]+)\s*\{\s*$')
ER_ATTRIBUTE = re.compile(r'^\s*([\w()\[\],-]+)\s+([\w-]+)((?:\s*,?\s*\b(?:PK|FK|UK)\b)*)\s*(?:"([^"]*)")?\s*$')


def parse_er(code: str, source: str = "") -> DataModel:
    """El modelo de un `erDiagram`. Lo que no se reconoce se ignora (Mermaid ya avisa de los errores al dibujar)."""
    tables: dict[str, list[Column]] = {}
    links, current = [], None
    for line in code.splitlines():
        if current is not None:
            if line.strip() == "}":
                current = None
            elif m := ER_ATTRIBUTE.match(line):
                comment = m[4] or ""
                tables[current].append(Column(m[2], m[1], frozenset(re.findall(r"PK|FK|UK", m[3] or "")),
                                              _mentions_index(comment), comment))
        elif m := ER_OPEN.match(line):
            current = m[1].strip('"')
            tables.setdefault(current, [])
        elif m := ER_LINK.match(line):
            links.append(Link(m[1].strip('"'), m[3].strip('"'), m[2], m[4].strip('"')))
    return DataModel(tuple(Table(n, tuple(cols)) for n, cols in tables.items()), tuple(links), source)


# --- CREATE TABLE ---

CREATE = re.compile(r'create\s+table\s+(?:if\s+not\s+exists\s+)?[`"\[]?([\w.]+)[`"\]]?\s*\((.*?)\)\s*(?:without\s+rowid\s*)?(?:strict\s*)?;',
                    re.I | re.S)
INDEX = re.compile(r'create\s+(unique\s+)?index\s+(?:if\s+not\s+exists\s+)?\S+\s+on\s+[`"\[]?([\w.]+)[`"\]]?\s*\(([^)]*)\)', re.I)
REFERENCES = re.compile(r'references\s+[`"\[]?([\w.]+)[`"\]]?', re.I)


def _split_top(text: str) -> list[str]:
    """Separa por comas que no están dentro de paréntesis: «a INTEGER, PRIMARY KEY (a, b)» → dos partes."""
    parts, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    return [p.strip() for p in parts + [text[start:]] if p.strip()]


def _names(text: str) -> list[str]:
    return [n.strip(' `"[]') for n in text.split(",") if n.strip()]


def parse_sql(text: str, source: str = "") -> DataModel:
    """El modelo de los CREATE TABLE (y CREATE INDEX) de un archivo .sql. Solo lo sencillo: lo que no se entiende,
    se ignora. Las claves foráneas salen de REFERENCES y de FOREIGN KEY."""
    text = re.sub(r"--[^\n]*|/\*.*?\*/", "", text, flags=re.S)  # sin comentarios
    tables: dict[str, dict[str, dict]] = {}
    links: list[Link] = []
    for name, body in CREATE.findall(text):
        columns: dict[str, dict] = {}
        for part in _split_top(body):
            low = part.lower()
            if low.startswith(("primary key", "constraint", "foreign key", "unique", "check")):
                inner = re.search(r"\(([^)]*)\)", part)
                cols = _names(inner[1]) if inner else []
                key = "PK" if "primary key" in low else "FK" if "foreign key" in low else "UK" if "unique" in low else ""
                for c in cols:
                    if c in columns and key:
                        columns[c]["keys"].add(key if not (key == "UK" and len(cols) > 1) else "")
                if key == "FK" and (ref := REFERENCES.search(part)):
                    links.append(Link(ref[1], name, "||--o{", cols[0] if cols else ""))
                continue
            words = part.split()
            col = words[0].strip('`"[]')
            info = {"type": words[1] if len(words) > 1 and not words[1].lower() in ("primary", "not", "references") else "",
                    "keys": set(), "indexed": False}
            if "primary key" in low:
                info["keys"].add("PK")
            if re.search(r"\bunique\b", low):
                info["keys"].add("UK")
            if ref := REFERENCES.search(part):
                info["keys"].add("FK")
                links.append(Link(ref[1], name, "||--o{", col))
            columns[col] = info
        tables[name] = columns
    for unique, table, cols in INDEX.findall(text):
        names = _names(cols)
        if table in tables and names and names[0] in tables[table]:
            tables[table][names[0]]["indexed"] = True  # un índice sirve para buscar por su primera columna
            if unique and len(names) == 1:
                tables[table][names[0]]["keys"].add("UK")
    return DataModel(tuple(Table(t, tuple(Column(c, i["type"], frozenset(i["keys"] - {""}), i["indexed"])
                                          for c, i in cols.items())) for t, cols in tables.items()),
                     tuple(links), source)
