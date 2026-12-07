"""Avisos que se calculan sobre el diseño y el modelo de datos, SIN IA (el `DesignChecks` de DISEÑO.md).

No son errores: son las preguntas que haría alguien con experiencia al ver el diseño. Cada aviso dice qué pasa, por
qué importa y cómo se suele arreglar, para que quien empieza aprenda el criterio y no solo la regla. Los errores de
verdad (una relación con una ficha que no existe) los da `Design.problems()`.
"""
import re
from dataclasses import dataclass

from grasp.domain.data_model import DataModel
from grasp.domain.design import Card, Relation
from grasp.domain.process import plain

DESIGN, DATA = "diseño", "datos"
MANY_COLLABORATORS = 5
MAX_INHERITANCE = 2

# De quién puede depender cada rol: las flechas van hacia dentro, hacia el dominio (la regla de las flechas de Grasp)
ALLOWED = {
    "dominio": {"dominio"},
    "logica": {"dominio", "logica"},
    "efectos": {"dominio", "efectos"},
    "coordinacion": {"dominio", "logica", "efectos", "coordinacion"},
    "frontera": {"dominio", "coordinacion", "frontera"},
}


@dataclass(frozen=True)
class Check:
    area: str     # DESIGN o DATA: en qué vista sale
    subject: str  # la ficha o la tabla de la que habla
    what: str
    why: str
    fix: str

    def as_dict(self) -> dict:
        return self.__dict__.copy()


# «... y guarda», «... y los deshace»: una «y» seguida de un verbo (3.ª persona: acaba en -a o -e). Una «y» que
# cierra una lista («fichas, relaciones y estados») no cuenta. Es una pista, no una regla: por eso el aviso pregunta.
TWO_JOBS = re.compile(r"\by\s+(?:(?:lo|la|los|las|le|les|se)\s+)?([a-záéíóúñ]+[ae])\b")
NOT_VERBS = {"una", "esta", "ese", "este", "cada", "toda", "otra", "nunca", "siempre", "que", "donde", "mientras"}


def two_jobs(responsibility: str) -> bool:
    """¿La responsabilidad parece contar dos trabajos? Sin lo que va entre paréntesis, comillas o acentos graves."""
    text = re.sub(r"\([^)]*\)|`[^`]*`|«[^»]*»", "", responsibility.lower())
    return any(word not in NOT_VERBS for word in TWO_JOBS.findall(text))


def _role(card: Card) -> str:
    words = re.findall(r"\w+", plain(card.role))
    return words[0] if words else ""


def _dependencies(cards: tuple[Card, ...], relations: tuple[Relation, ...]) -> dict[str, set[str]]:
    """Ficha → fichas que necesita (por «Colabora con» o por cualquier relación que sale de ella), por nombre
    normalizado. Solo entre fichas que existen."""
    names = {plain(c.name) for c in cards}
    deps = {plain(c.name): {plain(n) for n in c.collaborators} & names for c in cards}
    for r in relations:
        if plain(r.origin) in names and plain(r.target) in names:
            deps[plain(r.origin)].add(plain(r.target))
    for name in deps:
        deps[name].discard(name)
    return deps


def _cycles(deps: dict[str, set[str]]) -> list[list[str]]:
    """Los ciclos de dependencias, cada uno una vez (empezando por su nombre menor)."""
    found: set[tuple[str, ...]] = set()

    def walk(path: list[str]):
        for nxt in sorted(deps.get(path[-1], ())):
            if nxt == path[0]:
                found.add(tuple(path))
            elif nxt not in path and nxt > path[0]:  # solo ciclos cuyo menor nombre es el primero: sin repetidos
                walk(path + [nxt])

    for start in sorted(deps):
        walk([start])
    return [list(c) for c in sorted(found, key=lambda c: (len(c), c))]


def design_checks(cards: tuple[Card, ...], relations: tuple[Relation, ...]) -> list[Check]:
    out: list[Check] = []
    by_name = {plain(c.name): c for c in cards}
    show = lambda n: by_name[n].name if n in by_name else n  # noqa: E731
    for c in cards:
        if two_jobs(c.responsibility):
            out.append(Check(DESIGN, c.name, f"¿«{c.name}» tiene dos trabajos? Su responsabilidad une dos acciones con «y».",
                             "Una clase con dos trabajos cambia por dos motivos distintos, y cada cambio puede romper "
                             "el otro trabajo (poca cohesión).",
                             "Cuenta su trabajo en una frase sin «y». Si no se puede, sepárala en dos fichas. Si las "
                             "dos acciones son el mismo trabajo visto por dos lados (enviar y recibir), déjala así."))
        if len(c.collaborators) >= MANY_COLLABORATORS:
            out.append(Check(DESIGN, c.name, f"«{c.name}» necesita a {len(c.collaborators)} clases.",
                             "Cada clase que necesita es un motivo más para romperse cuando otra cambia (mucho "
                             "acoplamiento), y suele indicar que hace demasiado.",
                             "Mira si parte de su trabajo es de otra clase, o si una clase intermedia puede agrupar "
                             "a varias de las que usa."))
        missing = [f"«{o}»" for o in c.collaborators if plain(o) not in by_name]
        if missing:
            listed = ", ".join(missing[:-1]) + " y " + missing[-1] if len(missing) > 1 else missing[0]
            out.append(Check(DESIGN, c.name, f"«{c.name}» colabora con {listed}, sin ficha.",
                             "Sin ficha no se sabe qué hace cada una, ni se puede dibujar ni comprobar esa dependencia.",
                             "Crea sus fichas o corrige cómo están escritos los nombres."))
        if _role(c) == "dominio" and not c.invariants.strip():
            out.append(Check(DESIGN, c.name, f"«{c.name}» es de dominio y no tiene invariantes.",
                             "El dominio guarda las reglas del problema. Si una clase de dominio no tiene nada que "
                             "proteger, quizá sea solo un dato, o sus reglas se han ido a otra clase.",
                             "Escribe lo que siempre tiene que ser verdad (el teléfono tiene 9 cifras) o piensa si "
                             "es solo un dato."))
    deps = _dependencies(cards, relations)
    for name, needed in deps.items():
        role = _role(by_name[name])
        for other in sorted(needed):
            other_role = _role(by_name[other])
            if role in ALLOWED and other_role in ALLOWED and other_role not in ALLOWED[role]:
                out.append(Check(DESIGN, show(name),
                                 f"«{show(name)}» ({role}) necesita a «{show(other)}» ({other_role}).",
                                 "Las flechas entre roles van hacia dentro, hacia el dominio: así lo que más cambia "
                                 "(pantallas, disco, red) no arrastra a lo que menos cambia (las reglas del problema).",
                                 f"Que sea «{show(other)}» quien use a «{show(name)}», o define junto a "
                                 f"«{show(name)}» una interfaz que «{show(other)}» implemente (inversión de "
                                 "dependencias)."))
    for cycle in _cycles(deps):
        loop = " → ".join(show(n) for n in cycle + [cycle[0]])
        out.append(Check(DESIGN, show(cycle[0]), f"Ciclo de dependencias: {loop}.",
                         "En un ciclo nada se puede cambiar, probar ni entender por separado: tocar una clase obliga "
                         "a revisar todas las del ciclo.",
                         "Rompe el ciclo por la flecha más débil: que una de las clases deje de necesitar a la "
                         "siguiente, o que ambas dependan de una interfaz."))
    parents = {plain(r.origin): plain(r.target) for r in relations if r.kind == "hereda de"}
    for child in sorted(parents):
        chain, seen = [child], {child}
        while chain[-1] in parents and parents[chain[-1]] not in seen:
            chain.append(parents[chain[-1]])
            seen.add(chain[-1])
        if len(chain) - 1 > MAX_INHERITANCE and child not in parents.values():  # solo desde el final de la cadena
            out.append(Check(DESIGN, show(child), f"Herencia de {len(chain) - 1} niveles: "
                             + " → ".join(show(n) for n in chain) + ".",
                             "Cada nivel hereda todo lo de arriba: un cambio arriba afecta a todo lo de abajo, y "
                             "cuesta saber de dónde viene cada cosa.",
                             "Prefiere la composición: que la clase tenga a otra en vez de ser otra."))
    implementers: dict[str, list[str]] = {}
    for r in relations:
        if r.kind == "implementa":
            implementers.setdefault(plain(r.target), []).append(r.origin)
    for interface, classes in sorted(implementers.items()):
        if len(classes) == 1:
            out.append(Check(DESIGN, show(interface), f"La interfaz «{show(interface)}» solo la implementa «{classes[0]}».",
                             "Una interfaz sirve para poder cambiar una pieza por otra. Con una sola implementación "
                             "es una capa más que todavía no se usa.",
                             "Si no hay una segunda en camino (otra base de datos, un doble para los tests), "
                             "quítala: se puede añadir cuando haga falta."))
    return out


def data_checks(model: DataModel) -> list[Check]:
    out: list[Check] = []
    where = f" (en `{model.source}`)" if model.source and model.source != "DISEÑO.md" else ""
    for t in model.tables:
        if not t.primary_key():
            out.append(Check(DATA, t.name, f"La tabla «{t.name}» no tiene clave primaria{where}.",
                             "Sin clave primaria no hay forma segura de señalar una fila concreta: ni para cambiarla "
                             "ni para que otra tabla apunte a ella. Pueden colarse filas repetidas.",
                             "Añade una columna `id` como PK, o marca como PK la columna (o columnas) que "
                             "identifican cada fila."))
        for c in t.columns:
            if "FK" in c.keys and not c.indexed and not ({"PK", "UK"} & c.keys):
                out.append(Check(DATA, t.name, f"La clave foránea «{t.name}.{c.name}» no tiene índice{where}.",
                                 "Cada vez que se busquen las filas que apuntan a otra (los mensajes de una "
                                 "conversación, por ejemplo), la base de datos tendrá que recorrer la tabla entera.",
                                 f"Crea un índice: `CREATE INDEX idx_{t.name}_{c.name} ON {t.name}({c.name});`. En "
                                 "el diagrama, escribe «índice» en el comentario de la columna."))
        stems: dict[str, list[str]] = {}
        for c in t.columns:
            if m := re.fullmatch(r"(.*?)_?(\d+)", c.name):
                stems.setdefault(m[1].lower(), []).append(c.name)
        for names in stems.values():
            if len(names) >= 2:
                out.append(Check(DATA, t.name, f"«{t.name}» tiene columnas numeradas: {', '.join(names)}{where}.",
                                 "¿Y si hace falta una más? Habría que cambiar la tabla. Además, buscar un valor "
                                 "obliga a mirar todas esas columnas. No cumple la primera forma normal: un valor "
                                 "por casilla y sin grupos que se repiten.",
                                 "Lleva esos valores a una tabla aparte, con una fila por valor y una clave foránea "
                                 f"a «{t.name}»."))
    for link in model.links:
        for name in (link.left, link.right):
            if not model.table(name):
                out.append(Check(DATA, name, f"Una relación nombra la tabla «{name}», que no está descrita{where}.",
                                 "Sin sus columnas no se sabe qué clave une las dos tablas.",
                                 "Añade la tabla con sus columnas o corrige el nombre."))
    return out
