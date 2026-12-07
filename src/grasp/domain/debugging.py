"""La depuración en seis pasos del manual (parte VII): el orden en que se busca un fallo sin parchear a ciegas.

Cuando los tests fallan, Grasp lleva a la persona paso a paso: el tutor ayuda solo en el paso en que está, y arriba
se ve cuál es. Se pasa al siguiente cuando la persona quiere, no cuando el modelo decide.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class DebugStep:
    title: str
    goal: str   # qué hay que conseguir en este paso
    done: str   # cuándo se puede pasar al siguiente

    def as_dict(self) -> dict:
        return {"title": self.title, "goal": self.goal, "done": self.done}


STEPS = (
    DebugStep("Lee el error de verdad",
              "La traza de abajo arriba hasta la primera línea de tu código, con el mensaje completo (y el «Caused by»). "
              "Si no hay error pero el resultado es raro, escribe exacto «esperaba X, obtuve Y».",
              "Puedes decir en una frase qué falla y en qué línea de tu código."),
    DebugStep("Reprodúcelo de forma fiable",
              "El mínimo dato de entrada que lo dispara, convertido en un test: será el test del arreglo.",
              "Hay un test que falla siempre por este motivo. Si no puedes reproducirlo, aún no puedes arreglarlo."),
    DebugStep("Localiza partiendo por la mitad",
              "Mira los valores a la entrada y a la salida de cada paso (un print temporal o el depurador): el primer "
              "valor incorrecto acota el fallo al paso anterior. ¿Antes funcionaba? Busca el cambio que lo rompió.",
              "Sabes en qué función o en qué línea aparece el primer valor incorrecto."),
    DebugStep("Hipótesis, predice y verifica",
              "Una hipótesis concreta sobre la causa. Antes de mirar, di qué verás si es cierta. Cambia una sola "
              "cosa a la vez: si cambias dos y funciona, no sabes cuál era.",
              "Puedes explicar la causa en una frase, y lo que predijiste se ha cumplido."),
    DebugStep("Arregla la causa, no el síntoma",
              "Cambia lo que provoca el fallo, no lo que lo hace visible: un «if x is None» para que no pete, sin "
              "saber por qué era None, es esconder el error. Deja el test del paso 2: sin él, el error vuelve.",
              "El test del paso 2 pasa, y los demás también."),
    DebugStep("Limpia",
              "Quita los print temporales y las pruebas desechables: queda el arreglo y su test.",
              "Solo queda el arreglo y su test. «Funciona pero no sé por qué» no está arreglado: está aplazado."),
)
