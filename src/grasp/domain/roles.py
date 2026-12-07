"""Los roles del manual y la regla de las flechas: de quién puede depender cada uno.

- Dominio: los conceptos del problema y sus reglas. No depende de nada.
- Lógica: decide (calcula, elige) a partir del dominio, sin tocar el mundo.
- Efectos: toca el mundo de fuera (disco, red, base de datos).
- Coordinación: une las piezas para cumplir un caso de uso.
- Frontera: habla con la persona o con otros sistemas (pantallas, rutas, mensajes).

Las flechas van hacia dentro, hacia el dominio: lo que más cambia (pantallas, disco) no arrastra a lo que menos
cambia (las reglas). La usan los avisos del diseño (fichas), el perfil «por roles» (carpetas del código) y el test
de las flechas que Grasp ofrece crear en los proyectos.
"""
DOMAIN, LOGIC, EFFECTS, COORDINATION, BOUNDARY = "dominio", "logica", "efectos", "coordinacion", "frontera"
ROLES = (DOMAIN, LOGIC, EFFECTS, COORDINATION, BOUNDARY)  # de dentro afuera
NAMES = {DOMAIN: "Dominio", LOGIC: "Lógica", EFFECTS: "Efectos", COORDINATION: "Coordinación", BOUNDARY: "Frontera"}

ALLOWED = {
    DOMAIN: {DOMAIN},
    LOGIC: {DOMAIN, LOGIC},
    EFFECTS: {DOMAIN, EFFECTS},
    COORDINATION: {DOMAIN, LOGIC, EFFECTS, COORDINATION},
    BOUNDARY: {DOMAIN, COORDINATION, BOUNDARY},
}

# Nombres de carpeta de cada rol (en minúsculas y sin tildes), en español y en inglés
FOLDERS = {
    DOMAIN: ("dominio", "domain", "core"),
    LOGIC: ("logica", "logic", "rules", "reglas"),
    EFFECTS: ("efectos", "effects", "infra", "infrastructure", "infraestructura", "adapters", "adaptadores",
              "persistence", "persistencia"),
    COORDINATION: ("coordinacion", "app", "application", "aplicacion", "services", "servicios", "usecases",
                   "casos_de_uso"),
    BOUNDARY: ("frontera", "web", "ui", "api", "cli", "gui", "interfaz"),
}

WHY = ("las flechas entre roles van hacia dentro, hacia el dominio: así lo que más cambia (pantallas, disco, red) "
       "no arrastra a lo que menos cambia (las reglas del problema)")


def role_of_folder(name: str) -> str | None:
    """El rol de una carpeta por su nombre, o None si no es de ningún rol."""
    name = name.lower()
    return next((role for role, names in FOLDERS.items() if name in names), None)


def allowed(user: str, used: str) -> bool:
    """¿Puede `user` depender de `used`? Los roles que no son del manual no se comprueban."""
    return user not in ALLOWED or used not in ALLOWED or used in ALLOWED[user]
