// Markdown, fórmulas (KaTeX) y diagramas (Mermaid). marked, DOMPurify, katex y mermaid son globales: los cargan
// los <script> clásicos de index.html antes que los módulos.

// Fórmulas ($...$ en línea, $$...$$ aparte, o \(...\) y \[...\]): se apartan antes de marked, que estropearía
// los _ y las \ de LaTeX, y se dibujan con KaTeX. Lo que hay dentro de `código` no se toca.
// $ en línea: sin espacio tras el primero ni antes del segundo, y sin número detrás ("de $5 a $10" no es fórmula)
const MATH = /(```[\s\S]*?```|~~~[\s\S]*?~~~|`[^`\n]*`)|\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|\$([^\s$](?:[^$\n]*[^\s$])?)\$(?!\d)/g;
// Markdown → HTML con marked; DOMPurify quita cualquier <script> u HTML peligroso que pudiera escribir el modelo
// (se limpia al final, con las fórmulas ya dentro)
// Documento Markdown (```markdown) con bloques de código dentro: el primer ``` de dentro lo cerraría.
// Se busca dónde acaba de verdad y sus marcas de fuera pasan a ~~~. Misma regla que normalize_fences (logic/reply_parser.py)
function normalizeFences(md) {
  const fences = [...md.matchAll(/^[ \t]*```([\w#+.-]*)[^\n]*$/gm)];
  const pairsOk = (list) => list.length % 2 === 0 && list.every((f, i) => i % 2 === 0 || !f[1]);
  const swaps = [];
  for (let k = 0; k < fences.length;) {
    if (/^(markdown|md)$/i.test(fences[k][1])) {
      const rest = fences.slice(k + 1);
      // la última que deja bien emparejado lo de dentro y lo de después; si ninguna (marca suelta de más),
      // la última que deja bien lo de dentro
      const bare = rest.map((f, j) => j).reverse().filter((j) => !rest[j][1] && pairsOk(rest.slice(0, j)));
      const end = bare.find((j) => pairsOk(rest.slice(j + 1))) ?? (bare.length ? bare[0] : -1);
      if (end > 0) {
        swaps.push(fences[k], fences[k + 1 + end]);
        const after = fences.slice(k + 2 + end);
        if (after.length % 2 && pairsOk(after.slice(0, -1)) && !after[after.length - 1][1]) {
          swaps.push(after[after.length - 1]);  // la marca suelta del final: sobra y convertiría el resto en código
          break;
        }
        k += end + 2; continue;
      }
    }
    k += 2;
  }
  const stray = swaps.length % 2 ? swaps[swaps.length - 1] : null;
  for (const f of [...swaps].sort((a, b) => b.index - a.index)) {
    md = md.slice(0, f.index) + (f === stray ? "" : f[0].replace("```", "~~~")) + md.slice(f.index + f[0].length);
  }
  return md;
}
export function render(md) {
  md = normalizeFences(md);
  const formulas = [];
  const text = md.replace(MATH, (all, code, block, block2, inline2, inline) => {
    if (code) return code;
    const display = block !== undefined || block2 !== undefined;
    formulas.push(katex.renderToString(block ?? block2 ?? inline2 ?? inline,
                                       { displayMode: display, throwOnError: false, output: "html" }));
    return "@@FORMULA" + (formulas.length - 1) + "@@";
  });
  return DOMPurify.sanitize(marked.parse(text).replace(/@@FORMULA(\d+)@@/g, (_, i) => formulas[i]));
}
const dark = matchMedia("(prefers-color-scheme: dark)").matches;
mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: dark ? "dark" : "neutral" });

// Los bloques ```mermaid se convierten en diagramas (solo con la respuesta completa, no a medias)
// Si un diagrama tiene errores se queda como código, que se puede leer y corregir: Mermaid pondría en su lugar
// un cartel de «Syntax error» que no dice nada útil.
export async function drawDiagrams(container) {
  const nodes = [];
  for (const code of container.querySelectorAll("pre > code.language-mermaid")) {
    if (!(await mermaid.parse(code.textContent, { suppressErrors: true }))) continue;
    const div = document.createElement("div");
    div.className = "mermaid";
    div.textContent = code.textContent;
    code.parentElement.replaceWith(div);
    nodes.push(div);
  }
  if (nodes.length) await mermaid.run({ nodes }).catch(() => {});
}
