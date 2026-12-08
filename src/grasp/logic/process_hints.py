"""Avisos de Grasp en «Desarrollo nuevo», sin IA: qué botón pulsar cuando la persona dice que está de acuerdo o pide
guardar en un documento.

Visto usando Grasp: a «Estoy de acuerdo» el modelo contestaba «Parte hecha.» sin guardar nada, y a «escríbelo tú en
el md» repetía el documento entero en el chat (en modo Tutor no se escribe ningún archivo). Lo que guarda es el botón
«Parte hecha»; Grasp lo dice él, sin esperar a que el modelo se acuerde.
Los avisos se enseñan, pero no se guardan en la conversación: si el modelo los viera en el historial, los imitaría.
ponytail: listas de palabras fijas, como data_question.py; una falsa alarma solo enseña una línea de más.
"""
import re

from grasp.domain.design_process import Part

AGREE = re.compile(r"(?<!\w)(de acuerdo|vale|perfecto|me parece bien|me gusta|ok|okay|correcto|genial|sí|"
                   r"sigamos|seguimos|siguiente|adelante|continuamos|continuemos)(?!\w)", re.I)
SAVE = re.compile(r"(?<!\w)(guárda|guarda|añáde|añade|incluye|inclúye|escríbe|escribe|mete|pon|apunta|actualiza)\w*"
                  r".{0,60}?(documento|\.md|(?<!\w)md(?!\w)|requisitos|diseño|archivo|fichero|carpeta)", re.I | re.S)
SHORT = 12  # palabras: «De acuerdo, pero cambia X» ya no es solo estar de acuerdo


def agrees(text: str) -> bool:
    """¿Es un mensaje corto de conformidad («Estoy de acuerdo», «Vale, sigamos»)?"""
    return len(text.split()) <= SHORT and bool(AGREE.search(text))


def wants_saved(text: str) -> bool:
    """¿Pide escribir algo en un documento («inclúyelo en el documento», «escríbelo tú en el md»)?"""
    return bool(SAVE.search(text))


def hint(text: str, part: Part) -> str | None:
    """El aviso para este mensaje, o None. part: la parte en la que está el desarrollo."""
    where = f"la sección «{part.heading}» en {part.document}"
    if wants_saved(text):
        return (f"*Para guardarlo, pulsa «Parte hecha»: escribe {where} con la última respuesta que la traiga. "
                "Pedírselo al tutor en modo Tutor no escribe ningún archivo.*\n\n")
    if agrees(text):
        return f"*Si estás de acuerdo, pulsa «Parte hecha»: es lo que guarda {where} y pasa a la parte siguiente.*\n\n"
    return None
