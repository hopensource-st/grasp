"""¿Es una pregunta de análisis de datos o estadística? Sin IA: por sus palabras, como error_trace con los errores.

Si lo es, el tutor responde con el guion de datos (DATA_INSTRUCTIONS en prompts/tutor.py).
ponytail: lista de palabras fija; una falsa alarma solo cuesta unos tokens. Si se queda corta, ampliar la lista.
Se dejan fuera palabras que también salen al programar aplicaciones (SQL, consulta, datos, muestra...).
"""
import re

TERMS = (
    "estadístic", "regresi", "correlaci", "p-valor", "p valor", "pvalor", "p-value", "hipótesis", "contraste de",
    "prueba t", "t de student", "t-test", "ttest", "welch", "mann-whitney", "wilcoxon", "anova", "chi-cuadrado",
    "chi cuadrado", "chi2", "varianza", "desviación típica", "desviación estándar", "media", "mediana", "moda",
    "percentil", "cuartil", "normalidad", "distribución normal", "intervalo de confianza", "muestreo",
    "tamaño de muestra", "outlier", "atípic", "clustering", "k-means", "kmeans", "random forest",
    "árbol de decisión", "árboles de decisión", "xgboost", "red neuronal", "redes neuronales", "sobreajuste",
    "overfitting", "validación cruzada", "cross-valid", "accuracy", "recall", "f1", "auc", "curva roc",
    "matriz de confusión", "pandas", "dataframe", "numpy", "scipy", "statsmodels", "sklearn", "scikit",
    "tidyverse", "dplyr", "ggplot", "serie temporal", "series temporales", "arima", "estacionalidad", "bayes",
    "bayesian", "dataset", "machine learning", "aprendizaje automático", "test a/b", "a/b test",
)
PATTERN = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(t) for t in TERMS) + ")", re.I)


def is_data_question(text: str) -> bool:
    return bool(PATTERN.search(text))
