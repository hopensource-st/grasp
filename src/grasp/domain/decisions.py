"""Las decisiones del proyecto (la sección «## Decisiones del proyecto» de DISEÑO.md) como tipos, de ida y vuelta.

Una decisión es una viñeta con su título en negrita y, si se quiere, su motivo y lo que cuesta:

    - **SQLite y no un servidor:** una sola persona en su ordenador. Motivo: no hay que instalar nada. Cuesta: si un
      día la usan varias personas a la vez, habrá que cambiar de base de datos.

Toda decisión tiene un precio (el compromiso): escribirlo obliga a pensarlo. Aceptar un aviso de Grasp también es
una decisión: «- **Aviso aceptado:** <el aviso> Motivo: ...». Mientras esté, ese aviso no vuelve a salir.

Como las fichas (domain/design.py), lo que no se toca se devuelve tal cual: la persona puede editar la sección a mano.
"""
import re
import unicodedata
from dataclasses import dataclass, field

SECTION = "## Decisiones del proyecto"
ACCEPTED = "Aviso aceptado"
BULLET = re.compile(r"^[-*][ \t]+(?:\*\*(?P<title>[^*]+?)\*\*[ \t]*:?[ \t]*)?(?P<rest>.*?)[ \t]*$")
HEADING2 = re.compile(r"^##[ \t]+(.+?)[ \t]*$")
REASON = re.compile(r"[ \t]*\bMotivo:[ \t]*")
COST = re.compile(r"[ \t]*\bCuesta:[ \t]*")
LATER = ("plan",)  # una sección nueva va delante del plan, si lo hay


class DecisionError(ValueError):
    """Una operación sobre las decisiones que no vale, con el motivo escrito para la persona."""


def _plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn").strip()


@dataclass(frozen=True)
class Decision:
    title: str
    text: str
    reason: str = ""
    cost: str = ""
    source: str | None = field(default=None, compare=False, repr=False)

    @property
    def accepted(self) -> bool:
        """¿Es un aviso aceptado? Su texto es el aviso, tal como lo escribe Grasp."""
        return _plain(self.title) == _plain(ACCEPTED)

    def render(self) -> str:
        if self.source is not None:
            return self.source
        head = f"- **{self.title.strip().rstrip(':')}:** " if self.title.strip() else "- "
        parts = [self.text.strip()] + [f"{label}: {value.strip()}" for label, value in
                                        (("Motivo", self.reason), ("Cuesta", self.cost)) if value.strip()]
        # cada parte acaba en punto antes de la siguiente: «una persona. Cuesta: ...»
        parts = [p if i == len(parts) - 1 or p.endswith((".", "?", "!", "»", ":")) else p + "."
                 for i, p in enumerate(parts)]
        return head + " ".join(parts) + "\n"

    def as_dict(self) -> dict:
        return {"title": self.title, "text": self.text, "reason": self.reason, "cost": self.cost,
                "accepted": self.accepted}


def _parse(source: str) -> Decision:
    m = BULLET.match(" ".join(line.strip() for line in source.splitlines()))
    rest = m["rest"]
    cost = ""
    if c := COST.search(rest):
        rest, cost = rest[:c.start()], rest[c.end():]
    reason = ""
    if r := REASON.search(rest):
        rest, reason = rest[:r.start()], rest[r.end():]
    return Decision((m["title"] or "").strip().rstrip(":"), rest.strip(), reason.strip(), cost.strip(), source)


def _section(lines: list[str]) -> tuple[int, int] | None:
    """(primera línea tras el título, línea donde acaba) de la sección de decisiones, o None si no hay."""
    start = next((i for i, l in enumerate(lines) if (m := HEADING2.match(l.rstrip("\r\n")))
                  and _plain(m[1]).startswith("decisiones")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if HEADING2.match(lines[i].rstrip("\r\n"))), len(lines))
    return start + 1, end


def _items(lines: list[str], start: int, end: int) -> list[tuple[int, int]]:
    """(inicio, fin) de cada viñeta de la sección, con sus líneas de continuación (sangradas)."""
    items, i = [], start
    while i < end:
        if BULLET.match(lines[i].rstrip("\r\n")) and not lines[i][:1].isspace():
            j = i + 1
            while j < end and lines[j].strip() and lines[j][:1].isspace():
                j += 1
            items.append((i, j))
            i = j
        else:
            i += 1
    return items


def parse_decisions(text: str | None) -> list[Decision]:
    lines = (text or "").splitlines(keepends=True)
    found = _section(lines)
    if not found:
        return []
    return [_parse("".join(lines[a:b])) for a, b in _items(lines, *found)]


def check_key(what: str) -> str:
    """Cómo se compara el texto de un aviso con el de un aviso aceptado: sin mayúsculas ni tildes."""
    return _plain(what)


def accepted_checks(text: str | None) -> set[str]:
    """Los avisos aceptados (su texto, con check_key) para no volver a enseñarlos."""
    return {check_key(d.text) for d in parse_decisions(text) if d.accepted}


def _find(decisions: list[Decision], title: str, text: str) -> int | None:
    return next((i for i, d in enumerate(decisions)
                 if _plain(d.title) == _plain(title) and _plain(d.text) == _plain(text)), None)


def with_decision(text: str | None, decision: Decision, old: tuple[str, str] | None = None) -> str:
    """El documento con la decisión añadida o, si se da `old` (título y texto de antes), cambiada. Lanza
    DecisionError si falta algo o si `old` ya no está."""
    if not decision.text.strip():
        raise DecisionError("Una decisión necesita su texto: qué se decide.")
    if not decision.accepted and not decision.title.strip():
        raise DecisionError("Una decisión necesita un título corto: de qué trata.")
    doc = (text or "")
    newline = "\r\n" if "\r\n" in doc else "\n"
    lines = doc.splitlines(keepends=True)
    rendered = Decision(decision.title, decision.text, decision.reason, decision.cost).render().replace("\n", newline)
    found = _section(lines)
    decisions = parse_decisions(doc)
    if old is not None:
        at = _find(decisions, *old)
        if at is None:
            raise DecisionError("Esa decisión ya no está en DISEÑO.md: puede que se haya cambiado a mano. Vuelve a abrirla.")
        a, b = _items(lines, *found)[at]
        return "".join(lines[:a]) + rendered + "".join(lines[b:])
    if _find(decisions, decision.title, decision.text) is not None:
        raise DecisionError("Esa decisión ya está escrita.")
    if found:
        start, end = found
        items = _items(lines, start, end)
        at = items[-1][1] if items else start + (1 if start < end and not lines[start].strip() else 0)
        if at > 0 and not lines[at - 1].endswith(("\n", "\r")):
            lines[at - 1] += newline
        return "".join(lines[:at]) + rendered + "".join(lines[at:])
    block = f"{SECTION}{newline}{newline}{rendered}"
    later = next((i for i, l in enumerate(lines) if (m := HEADING2.match(l.rstrip("\r\n")))
                  and _plain(m[1]).startswith(LATER)), None)
    if later is not None:
        return "".join(lines[:later]) + block + newline + "".join(lines[later:])
    if not doc:
        return block
    return doc + (newline if doc.endswith("\n") else newline * 2) + block


def without_decision(text: str | None, title: str, decision_text: str) -> str:
    """El documento sin esa decisión. Lanza DecisionError si no está."""
    doc = text or ""
    lines = doc.splitlines(keepends=True)
    at = _find(parse_decisions(doc), title, decision_text)
    if at is None:
        raise DecisionError("Esa decisión ya no está en DISEÑO.md.")
    a, b = _items(lines, *_section(lines))[at]
    return "".join(lines[:a]) + "".join(lines[b:])
