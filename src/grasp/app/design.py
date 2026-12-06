"""El diseño del proyecto: verlo dibujado (y, con el editor, cambiarlo). Une la sesión con logic/diagrams.py."""
from grasp.app.session import Session
from grasp.domain.design import Design
from grasp.effects.workspace import WorkspaceError
from grasp.logic.diagrams import design_views


class DesignService:
    def __init__(self, session: Session):
        self.session = session

    def view(self) -> dict:
        """«Ver diseño»: las siete vistas con su «cómo se lee» y los avisos de lo que no cumple las reglas.
        Lanza WorkspaceError si no hay carpeta abierta."""
        if self.session.workspace is None:
            raise WorkspaceError("Primero abre la carpeta del proyecto.")
        requirements, design = self.session.read_requirements(), self.session.read_design()
        problems = Design.parse((requirements or "") + "\n" + (design or "")).problems()
        return {"views": [v.as_dict() for v in design_views(requirements, design)], "problems": problems}
