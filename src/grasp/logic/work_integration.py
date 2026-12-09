"""Integrar un cambio terminado (funcionalidad o reestructuración) en DISEÑO.md: lo importante pasa al proyecto.

DISEÑO.md dice cómo es el sistema; el archivo del cambio, qué se decidió y por qué. Al integrar:
- las fichas nuevas se añaden y las que cambian se sustituyen (por su nombre);
- los contratos que cambian se añaden a «## Contratos», bajo un «### » con el nombre del cambio;
- los pasos se añaden al plan, también bajo su «### », y se siguen con «Paso del plan»;
- «## Historial de cambios» gana una línea con el enlace al archivo, para saber de dónde viene cada cosa.
El archivo del cambio se queda, con «- Estado: integrado (fecha)».

Lógica pura: recibe textos y devuelve textos.
"""
import re
from dataclasses import replace

from grasp.domain.design import Design, DesignError
from grasp.domain.work_item import (CONTRATOS, DUELE, FICHAS, FRASE, INTEGRATED, KINDS, PASOS, WorkError, WorkItem,
                                    WorkPart)
from grasp.logic.part_forms import without_answers

PLAN_HEADING = "## Plan de implementación"
CONTRACTS_HEADING = "## Contratos"
HISTORY_HEADING = "## Historial de cambios"
STATUS = re.compile(r"^([ \t]*[-*][ \t]+\**estado\**[ \t]*:).*$", re.M | re.I)
CHANGE_LINE = re.compile(r"^[ \t]*-[ \t]+Cambio:.*\n?", re.M)  # «- Cambio: nueva», solo para el archivo del cambio


def _body(item: WorkItem, part: WorkPart) -> str | None:
    """La sección de esa parte sin las respuestas guardadas, o None si no está, se saltó o no es de este tipo."""
    if part not in item.parts or item.skip_reason(part) is not None:
        return None
    text = item.section(part)
    return without_answers(text).strip() if text else None


def _append_to_section(document: str, prefix: str, block: str, heading: str) -> str:
    """Añade el bloque al final de la sección cuyo título empieza por `prefix` («## Plan» vale para «## Plan de
    implementación»). Si no hay, crea al final del documento la sección `heading`."""
    lines = document.split("\n")
    start = next((i for i, line in enumerate(lines) if line.lower().startswith(prefix.lower())), None)
    if start is None:
        return document.rstrip("\n") + f"\n\n{heading}\n\n{block.strip()}\n"
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    while end > start + 1 and not lines[end - 1].strip():  # el bloque va tras el último texto, no tras los huecos
        end -= 1
    return "\n".join(lines[:end] + ["", block.strip(), ""] + lines[end:]).rstrip("\n") + "\n"


def _summary(item: WorkItem) -> str:
    """Una línea para el historial: la frase de la funcionalidad, o qué dolía en una reestructuración."""
    body = _body(item, FRASE) or _body(item, DUELE) or ""
    first = next((line.strip("- ").strip() for line in body.splitlines() if line.strip()), "")
    return first[:200]


def integrate(design: str | None, item: WorkItem, today: str) -> tuple[str, str]:
    """(DISEÑO.md, archivo del cambio) tras integrarlo. Lanza WorkError si aún no está terminado, ya se integró o sus
    fichas no valen (p. ej. una sin responsabilidad)."""
    if item.status == INTEGRATED:
        raise WorkError(f"«{item.name}» ya está integrado en DISEÑO.md.")
    if item.current is not None:
        raise WorkError(f"Aún falta la parte «{item.current.heading}». Termínala (o, si se puede, márcala como «no hace "
                        "falta») antes de integrar.")
    title = f"### {KINDS[item.kind]}: {item.name}"
    project = Design.parse(design or "")
    try:
        for card in Design.parse(CHANGE_LINE.sub("", _body(item, FICHAS) or "")).cards:
            project = project.with_card(replace(card, source=None))
    except DesignError as e:
        raise WorkError(f"No se puede integrar: {e}") from e
    text = project.render() or "# Diseño de la aplicación\n"
    if contracts := _body(item, CONTRATOS):
        text = _append_to_section(text, CONTRACTS_HEADING, f"{title}\n\n{contracts}", CONTRACTS_HEADING)
    if steps := _body(item, PASOS):
        text = _append_to_section(text, "## Plan", f"{title}\n\n{steps}", PLAN_HEADING)
    summary = _summary(item)
    line = f"- [{item.name}]({item.path}), {item.kind}, integrado el {today}" + (f": {summary}" if summary else "")
    text = _append_to_section(text, HISTORY_HEADING, line, HISTORY_HEADING)
    return text, STATUS.sub(lambda m: f"{m[1]} {INTEGRATED} ({today})", item.text, count=1)
