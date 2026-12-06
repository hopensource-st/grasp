"""El Markdown del mapa de arquitectura (ARQUITECTURA.md): capas, qué hace cada archivo y cómo se conectan.

La estructura sale de code_structure (exacta); las descripciones de una frase las escribe el modelo.
"""
from pathlib import PurePosixPath

from grasp.domain.documents import MAP_MARKER
from grasp.domain.project_profile import ProjectProfile
from grasp.logic.code_structure import FileInfo, Violation


def render_map(name: str, profile: ProjectProfile, files: list[FileInfo], descriptions: dict[str, str],
               violations: list[Violation]) -> str:
    """Construye el Markdown del mapa. Función pura: mismos datos, mismo resultado."""
    lines = [f"{MAP_MARKER} Se actualiza solo tras cada cambio en el código; los cambios a mano se perderán. -->",
             f"# Arquitectura: {name}", "",
             f"Tipo de proyecto: {profile.name}.", "", profile.map_intro, ""]

    by_layer = {layer: sorted((f for f in files if f.layer == layer), key=lambda f: f.path) for layer in profile.layers}
    for layer, layer_files in by_layer.items():
        if not layer_files:
            continue
        lines += [f"## {layer}", ""]
        for f in layer_files:
            lines.append(f"- `{f.path}`: {descriptions.get(f.path, '')}")
            names = [f"`{c}`" for c in f.classes] or [f"`{fn}()`" for fn in f.functions[:6]]
            if names:
                lines.append(f"  - {'Clases' if f.classes else 'Funciones'}: {', '.join(names)}")
        lines.append("")

    lines += ["## Conexiones", "", "```mermaid", "flowchart LR"]
    ordered = [f for layer_files in by_layer.values() for f in layer_files]
    ids = {f.path: f"n{i}" for i, f in enumerate(ordered)}
    file_names = [PurePosixPath(f.path).name for f in ordered]
    for layer, layer_files in by_layer.items():
        if layer_files:
            lines.append(f"  subgraph {layer}")
            for f in layer_files:
                label = PurePosixPath(f.path).name
                if file_names.count(label) > 1:  # dos archivos con el mismo nombre: mostrar la ruta
                    label = f.path
                # sin comillas, y "_" como código de carácter: Mermaid convertiría __main__ en negrita
                label = label.replace('"', "").replace("_", "#95;")
                lines.append(f'    {ids[f.path]}["{label}"]')
            lines.append("  end")
    bad = {(v.source.path, v.target.path) for v in violations}
    red_edges = []
    edge = 0
    for f in ordered:
        for target in sorted(f.uses):
            if target in ids:
                if (f.path, target) in bad:
                    lines.append(f"  {ids[f.path]} -. no permitido .-> {ids[target]}")
                    red_edges.append(edge)
                else:
                    lines.append(f"  {ids[f.path]} --> {ids[target]}")
                edge += 1
    if red_edges:
        lines.append(f"  linkStyle {','.join(map(str, red_edges))} stroke:#c0392b,stroke-width:2px")
    lines += ["```", "", "## Reglas de arquitectura", ""]
    lines += [f"- **Incumple:** {v}" for v in violations] or ["- Cumple: no hay dependencias prohibidas entre capas."]
    return "\n".join(lines) + "\n"
