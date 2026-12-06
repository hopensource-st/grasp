"""Los modelos de IA que se ofrecen al usuario: uno ligero, uno potente y uno para teoría y datos.

Se cambian editando DEFAULT_OPTIONS o, sin recompilar, con GRASP_MODEL_LIGERO / GRASP_MODEL_POTENTE / GRASP_MODEL_DATOS.
"""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class ModelOption:
    id: str                 # nombre exacto en Ollama
    name: str
    size_gb: float | None   # lo que ocupa la descarga (None si no se sabe)
    min_vram_gb: int        # memoria de tarjeta gráfica a partir de la que se recomienda
    description: str
    # Memoria de trabajo (contexto) en tokens. Más contexto = caben archivos más grandes, pero usa más
    # memoria de la tarjeta. Si no cabe entero en la tarjeta, parte va al procesador y va MUCHO más lento.
    # Medido en una RTX 4070 (12 GB): 14B entero en la tarjeta hasta 9216 (49 tok/s); con 12288, 10 % en CPU (30 tok/s).
    # ponytail: valor fijo para tarjetas de 12 GB; con más memoria, subirlo con GRASP_CONTEXT_TOKENS
    context_tokens: int = 8192
    recommendable: bool = True  # False: no se recomienda por la tarjeta (es para un uso concreto, lo elige la persona)


DEFAULT_OPTIONS = (
    ModelOption("qwen2.5-coder:7b", "Ligero", 4.7, 6,
                "Rápido. Funciona bien en la mayoría de ordenadores.", context_tokens=16384),
    ModelOption("qwen2.5-coder:14b", "Potente", 9.0, 11,
                "Explica mejor y se equivoca menos. Más lento y necesita más memoria.", context_tokens=9216),
    # Medido en la RTX 4070: entero en la tarjeta (8,1 GB) con 8192 y con 16384 de contexto
    ModelOption("gemma4:12b", "Teoría y datos", 7.3, 9,
                "Razona mejor la estadística y los algoritmos. Unas 3 veces más lento que el Potente.",
                context_tokens=16384, recommendable=False),
)


def build_options(light: str | None = None, powerful: str | None = None,
                  data: str | None = None) -> tuple[ModelOption, ...]:
    """Las opciones por defecto, sustituyendo el modelo ligero, el potente y/o el de datos si se indican.
    De un modelo puesto a mano no se conoce el tamaño, así que no se muestra."""
    options = []
    for option, custom in zip(DEFAULT_OPTIONS, (light, powerful, data), strict=True):
        options.append(replace(option, id=custom, size_gb=None) if custom and custom != option.id else option)
    return tuple(options)


def find_option(model_id: str, options=DEFAULT_OPTIONS) -> ModelOption | None:
    return next((o for o in options if o.id == model_id), None)


def recommended_option(vram_gb: float | None, options=DEFAULT_OPTIONS) -> ModelOption:
    """El modelo más grande que cabe en la tarjeta gráfica; el ligero si no se sabe."""
    fitting = [o for o in options if o.recommendable and vram_gb is not None and vram_gb >= o.min_vram_gb]
    return fitting[-1] if fitting else options[0]
