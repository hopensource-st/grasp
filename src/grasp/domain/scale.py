"""La calculadora de escala: cuentas «de servilleta» para saber cuánta carga tendrá un sistema. Sin IA.

Se parte de lo que la persona sabe o puede estimar (cuántos usuarios, cuántas cosas hace cada uno al día, cuánto
ocupa lo que se guarda) y salen las cifras que deciden el diseño: peticiones por segundo, de media y en el pico, y
cuántos datos se acumulan. Cada cifra lleva su cuenta a la vista, porque lo que enseña es la cuenta.

    Usuarios activos al día × acciones de cada uno = acciones al día
    Acciones al día ÷ 86.400 segundos = peticiones por segundo de media
    Media × pico (unas 10 veces) = peticiones por segundo en el momento de más uso
    Escrituras al día × lo que ocupa cada una = datos al día; × 365 = al año
"""
import math
import re
import unicodedata
from dataclasses import dataclass

SECONDS_PER_DAY = 86_400
SECTION_HEADING = "## Escala"
# las secciones de las partes que van después de la escala: «## Escala» nueva se pone delante de la primera que haya
LATER = ("contratos", "api", "arquitectura", "stack", "datos", "fichas", "clases", "relaciones", "secuencia",
         "pseudocodigo", "estados", "blindar", "recursos", "cuellos", "plan")


class ScaleError(ValueError):
    """Un dato de la calculadora que no vale, con el motivo escrito para la persona."""


@dataclass(frozen=True)
class Load:
    users: float        # usuarios activos al día
    actions: float      # acciones de cada uno al día
    reads: float        # qué parte son lecturas, en %
    item_bytes: float   # lo que ocupa cada dato que se guarda (cada escritura)
    years: float = 5    # cuántos años se guardan los datos
    peak: float = 10    # cuántas veces más que la media en el momento de más uso

    def check(self) -> None:
        if self.users <= 0 or self.actions <= 0:
            raise ScaleError("Hacen falta usuarios y acciones al día, mayores que cero.")
        if not 0 <= self.reads <= 100:
            raise ScaleError("La parte de lecturas va de 0 a 100 %.")
        if self.item_bytes < 0 or self.years <= 0:
            raise ScaleError("Lo que ocupa cada dato no puede ser negativo, y los años tienen que ser más de cero.")
        if self.peak < 1:
            raise ScaleError("El pico es cuántas veces más que la media: como poco, 1.")


@dataclass(frozen=True)
class Figure:
    label: str
    value: str
    how: str  # la cuenta


@dataclass(frozen=True)
class Estimate:
    figures: tuple[Figure, ...]
    meaning: tuple[str, ...]  # qué quieren decir las cifras para el diseño
    section: str              # la sección «## Escala» lista para REQUISITOS.md

    def as_dict(self) -> dict:
        return {"figures": [f.__dict__ for f in self.figures], "meaning": list(self.meaning), "section": self.section}


def number(x: float) -> str:
    """Una cifra a la española, sin más decimales de los que importan: 12.345 · 2,3 · 0,046."""
    if x >= 100 or x == int(x):
        text = f"{round(x):,}"
    elif x >= 1:
        text = f"{x:,.1f}"
    else:  # dos cifras significativas: 0,046
        text = f"{x:.{1 - math.floor(math.log10(x))}f}"
    return text.replace(",", " ").replace(".", ",").replace(" ", ".")


def size(n: float) -> str:
    """Bytes con su unidad (1 KB = 1.000 bytes: para estimar, mejor números redondos)."""
    for unit in ("bytes", "KB", "MB", "GB", "TB"):
        if n < 1000:
            return f"{number(n)} {unit}"
        n /= 1000
    return f"{number(n)} PB"


def _load_meaning(peak: float) -> str:
    if peak < 10:
        return "Menos de 10 peticiones por segundo en el pico: un solo ordenador con SQLite sobra. La carga no condiciona el diseño."
    if peak < 100:
        return "Decenas por segundo en el pico: un servidor con una base de datos normal lo aguanta sin trucos."
    if peak < 1000:
        return "Cientos por segundo en el pico: un servidor aguanta, pero hay que cuidar los índices y vigilar las consultas lentas."
    if peak < 10_000:
        return ("Miles por segundo en el pico: hace falta una caché para las lecturas y varias copias del servidor "
                "detrás de un balanceador, que reparte las peticiones.")
    return ("Decenas de miles por segundo o más: además de caché y varios servidores, copias de la base de datos para "
            "leer y repartir los datos entre varias bases (particionar) para poder escribir.")


def _data_meaning(total: float) -> str:
    if total < 10e9:
        return "Los datos caben de sobra en un solo disco."
    if total < 1e12:
        return "Los datos caben en un servidor, pero conviene pensar en copias de seguridad y en qué se puede borrar."
    if total < 100e12:
        return "Hacen falta varios discos o un almacenamiento en la nube; los datos antiguos pueden ir a un sitio más barato."
    return "Son tantos datos que hay que repartirlos entre muchas máquinas desde el principio."


def estimate(load: Load) -> Estimate:
    load.check()
    per_day = load.users * load.actions
    average = per_day / SECONDS_PER_DAY
    peak = average * load.peak
    reads, writes = peak * load.reads / 100, peak * (100 - load.reads) / 100
    writes_per_day = per_day * (100 - load.reads) / 100
    daily = writes_per_day * load.item_bytes
    yearly, total = daily * 365, daily * 365 * load.years
    figures = (
        Figure("Acciones al día", number(per_day), f"{number(load.users)} usuarios × {number(load.actions)} acciones"),
        Figure("Peticiones por segundo (media)", number(average), f"{number(per_day)} ÷ 86.400 segundos que tiene un día"),
        Figure("Peticiones por segundo (pico)", number(peak), f"{number(average)} × {number(load.peak)}: el momento de más uso"),
        Figure("Lecturas y escrituras por segundo (pico)", f"{number(reads)} y {number(writes)}",
               f"{number(load.reads)} % y {number(100 - load.reads)} % del pico"),
        Figure("Datos al día", size(daily), f"{number(writes_per_day)} escrituras × {size(load.item_bytes)}"),
        Figure("Datos al año", size(yearly), f"{size(daily)} × 365 días"),
        Figure(f"Datos en {number(load.years)} años", size(total), f"{size(yearly)} × {number(load.years)}"),
    )
    meaning = [_load_meaning(peak), _data_meaning(total)]
    if load.reads >= 90:
        meaning.append("Casi todo son lecturas: una caché (guardar a mano lo que más se pide) ayuda mucho.")
    elif load.reads <= 30:
        meaning.append("Muchas escrituras: lo primero que sufrirá es la base de datos.")
    section = "\n".join([
        SECTION_HEADING,
        f"- Usuarios: {number(load.users)} activos al día, {number(load.actions)} acciones cada uno "
        f"({number(load.reads)} % lecturas).",
        f"- Peticiones: {number(per_day)} al día ÷ 86.400 s = {number(average)} por segundo de media; "
        f"en el pico (× {number(load.peak)}), {number(peak)} por segundo ({number(reads)} lecturas y {number(writes)} escrituras).",
        f"- Datos: {number(writes_per_day)} escrituras al día × {size(load.item_bytes)} = {size(daily)} al día; "
        f"{size(yearly)} al año; {size(total)} en {number(load.years)} años.",
        "- Qué quiere decir: " + " ".join(meaning),
    ]) + "\n"
    return Estimate(figures, tuple(meaning), section)


def _plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn").strip()


def with_scale_section(document: str | None, section: str) -> str:
    """El documento con `section` en lugar de su «## Escala». Si no la tiene, va delante de la primera sección de
    una parte posterior (contratos, arquitectura...) o, si no hay ninguna, al final. El resto, intacto."""
    text = (document or "").replace("\r\n", "\n")
    lines = text.splitlines(keepends=True)
    headings = [(i, _plain(m[1])) for i, line in enumerate(lines) if (m := re.match(r"^##[ \t]+(.+?)[ \t]*$", line.rstrip("\n")))]
    current = next((i for i, h in headings if h.startswith("escala")), None)
    if current is not None:
        end = next((i for i, _ in headings if i > current), len(lines))
        tail = "".join(lines[end:])
        return "".join(lines[:current]) + section + ("\n" + tail if tail else "")
    later = next((i for i, h in headings if h.startswith(LATER)), None)
    if later is not None:
        return "".join(lines[:later]) + section + "\n" + "".join(lines[later:])
    if not text:
        return section
    return text + ("\n" if text.endswith("\n") else "\n\n") + section
