"""¿Trae una sección restos de la plantilla? Sin IA: frases de las instrucciones o huecos <…> sin rellenar.

Visto usando Grasp: el modelo copiaba tal cual «El problema con sus palabras, en una o dos frases…» y «# Nombre de
la aplicación», y «Parte hecha» lo guardaba en el documento como si fuera lo acordado. Se guarda igual (la persona
decide), pero se avisa con la frase, para que la cambie.
"""
import re

from grasp.prompts.process_scripts import PART_TEXTS

PREFIX = 35  # caracteres: basta para reconocer una frase de las instrucciones sin confundirla con contenido
# «<qué problema resuelve>»: dos o más palabras en minúscula; no «<Nombre>», «<https://…>» ni «<script>»
HOLE = re.compile(r"<[a-záéíóúñü]+(?: [a-záéíóúñü,]+)+>")
CODE = re.compile(r"`[^`]*`")  # lo que va entre comillas de código no cuenta
# lo que copiaban los formatos antiguos (sigue en conversaciones guardadas)
OLD_PHRASES = ("El problema con sus palabras, en una o dos frases", "Una o dos frases: qué problema resuelve",
               "Tipo de usuario: qué necesita hacer con la aplicación", "# Nombre de la aplicación")


def _plain(text: str) -> str:
    return " ".join(text.lower().split())


def _instruction_lines() -> list[str]:
    """Las frases de instrucciones de los formatos: ni títulos, ni tablas, ni la línea de alcance, ni ejemplos cortos."""
    lines = []
    for _, _, full, light in PART_TEXTS.values():
        for text in (full, light or ""):
            for line in text.splitlines():
                line = line.strip()
                if len(line) >= PREFIX and not line.startswith(("#", "|", "- Alcance", "<", "- <")):
                    lines.append(_plain(line)[:PREFIX])
    return lines + [_plain(p)[:PREFIX] for p in OLD_PHRASES]


INSTRUCTIONS = _instruction_lines()


def leftovers(sections: str) -> list[str]:
    """Las líneas de la sección que son restos de la plantilla (vacía si no hay)."""
    found = []
    for line in sections.splitlines():
        plain = _plain(line).lstrip("-* ")
        if HOLE.search(CODE.sub("", line)) or any(plain.startswith(i.lstrip("-* ")) for i in INSTRUCTIONS if i.lstrip("-* ")):
            found.append(line.strip())
    return found
