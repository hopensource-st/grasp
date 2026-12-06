"""Encabezados de cada bloque del contexto: le dicen al modelo qué es lo que va debajo."""

FILES_HEADER = ("Archivos del proyecto del usuario (contenido actual). Úsalos para responder "
                "y cita el archivo cuando hables de él:")

MAP_HEADER = "Mapa de arquitectura del proyecto del usuario (resumen de todos sus archivos y conexiones):\n\n"

REQUIREMENTS_HEADER = "Documento de requisitos y diseño acordado ({file}):\n\n"

OWN_DIFF_HEADER = "Lo que ha escrito la persona desde que empezó el paso (diff):\n\n"

ERROR_HEADER = ("Error que ha pegado la persona: {error}\n"
                "Sitios de su proyecto donde ha pasado (el primero es el más cercano al error; >> marca la línea):")

# Modo Revisar con avisos de Grasp (code_checks): debajo va la lista de avisos
FINDINGS_HEADER = ("Grasp ha encontrado automáticamente estos problemas en el código nuevo (la persona ya los ve). "
                   "Si alguno es de seguridad, ese es el problema más importante: explica el riesgo con un ejemplo "
                   "sencillo de cómo se aprovecharía y da una pista para arreglarlo.\n")
