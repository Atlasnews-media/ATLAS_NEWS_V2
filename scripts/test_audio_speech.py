import ast
import re
from pathlib import Path

from audio_speech import (
    LEXICON_REVISION,
    SPEECH_NORMALIZER_VERSION,
    is_question,
    normalize_dora_longform_paragraphs,
    normalize_for_kokoro_dora,
    normalize_for_speech,
    split_dora_sentences,
)


def check(source: str, expected: str, reference_date: str | None = None):
    actual = normalize_for_speech(source, reference_date)
    if actual != expected:
        raise AssertionError(f"{source!r} -> {actual!r}; esperado {expected!r}")


if SPEECH_NORMALIZER_VERSION != 5:
    raise AssertionError("Speech Normalizer debe publicar versión 5.")
if LEXICON_REVISION != 6:
    raise AssertionError("Lexicon productivo debe publicar revisión 6.")

check("Powell habló en Wall Street.", "Páuel habló en Uól Strít.")
check(
    "Para wealth management, la novedad reduce el valor de una apuesta simple.",
    "Para Uélth Mánichment, la novedad reduce el valor de una apuesta simple.",
)
check("El Dow Jones retrocede 1,86%.", "El Dáu Yóuns retrocede uno coma ochenta y seis por ciento.")

# Golden tests Lexicon rev.6: cobertura general de S&P sin romper S&P 500.
check("S&P mantuvo la nota.", "ese y pe mantuvo la nota.")
check(
    "S&P Global Ratings mantuvo la nota soberana.",
    "ese y pe Global Ratings mantuvo la nota soberana.",
)
check(
    "El S&P 500 ganó 0,51%.",
    "El ese y pe quinientos ganó cero coma cincuenta y uno por ciento.",
)

# Golden tests Lexicon V4: bypass aprobado por escucha humana.
check(
    "Arabia Saudita ensaya un bypass marítimo.",
    "Arabia Saudita ensaya un bái pas marítimo.",
)
check("El BY PASS reduce la dependencia.", "El bái pas reduce la dependencia.")
check("El by-pass logístico continúa.", "El bái pas logístico continúa.")
check("El by pass alternativo funciona.", "El bái pas alternativo funciona.")

# Golden tests Speech V5: verbalización financiera controlada.
check(
    "El IPC decidirá si esa repricing se consolida.",
    "El índice de precios al consumidor decidirá si esa revisión de expectativas se consolida.",
)
check(
    "Si el repricing de tasas continúa, los rendimientos largos seguirán bajo presión.",
    "Si el reajuste de expectativas sobre las tasas continúa, los rendimientos largos seguirán bajo presión.",
)
check(
    "Si la repricing de tasas continúa, el mercado ajustará precios.",
    "Si la revisión de expectativas sobre las tasas continúa, el mercado ajustará precios.",
)
check(
    "Si el repricing de duración continúa, los bonos reaccionarán.",
    "Si el reajuste de expectativas de larga duración continúa, los bonos reaccionarán.",
)
check(
    "La repricing de duración puede amplificarse.",
    "La revisión de expectativas de larga duración puede amplificarse.",
)
check(
    "El endurecimiento cross-asset refleja mayor prima por riesgo.",
    "El endurecimiento entre distintas clases de activos refleja mayor prima por riesgo.",
)

check("JPMorgan publicó su visión.", "Yéi pí Morgan publicó su visión.")
check("J.P. Morgan publicó su visión.", "Yéi pí Morgan publicó su visión.")
check("Los Treasuries reaccionaron.", "Los Tréchuri reaccionaron.")
check(
    "El Treasury subió y la Fed reaccionó.",
    "El bono del Tesoro estadounidense subió y la Reserva Federal reaccionó.",
)
check(
    "En la General queda el contexto completo.",
    "En la Portada queda el contexto completo.",
)
check(
    "Los ataques del sábado cambian la reapertura del lunes.",
    "Los ataques de ayer sábado cambian la reapertura de mañana lunes.",
    "2026-09-06",
)
check(
    "Para la reapertura del lunes hay una señal previa; el sábado apareció información nueva.",
    "Para la reapertura de mañana lunes hay una señal previa; ayer sábado apareció información nueva.",
    "2026-09-06",
)
check(
    "JPMorgan mira Treasuries mientras el Treasury a dos años reacciona.",
    "Yéi pí Morgan mira Tréchuri mientras el bono del Tesoro estadounidense a dos años reacciona.",
)
check(
    "El lunes pasado cambió la curva.",
    "El lunes pasado cambió la curva.",
    "2026-09-06",
)

# Golden tests del bug detectado el 2026-09-08.
check("Brent cerca de US$99.", "Brent cerca de noventa y nueve dólares.")
check("Brent llegó a USD $99.", "Brent llegó a noventa y nueve dólares.")
check(
    "El Brent ya había alcanzado US$97,5.",
    "El Brent ya había alcanzado noventa y siete coma cinco dólares.",
)
check(
    "El cobre superó US$14.500 por tonelada.",
    "El cobre superó catorce mil quinientos dólares por tonelada.",
)
check(
    "Los fondos retiraron US$11.120 millones.",
    "Los fondos retiraron once mil ciento veinte millones de dólares.",
)
check(
    "El comunicado sale a las 18:00 y el dato a las 08:00.",
    "El comunicado sale a las dieciocho horas y el dato a las ocho horas.",
)
check(
    "La reunión comienza a las 18:30.",
    "La reunión comienza a las dieciocho treinta horas.",
)
check(
    "El costo laboral subió 8,7% y la actividad 1,4%.",
    "El costo laboral subió ocho coma siete por ciento y la actividad uno coma cuatro por ciento.",
)
check(
    "El índice cayó -0,25%.",
    "El índice cayó menos cero coma veinticinco por ciento.",
)
check(
    "El costo medio llegó a 8.743 pesos.",
    "El costo medio llegó a ocho mil setecientos cuarenta y tres pesos.",
)
check(
    "El euro se ubicó en 1.100 pesos con 95 centavos.",
    "El euro se ubicó en mil cien pesos con 95 centavos.",
)

dora_continuous_cases = (
    ("1.098 pesos", "mil noventa y ocho pesos"),
    ("1.099 pesos", "mil noventa y nueve pesos"),
    ("1.100 pesos", "mil cien pesos"),
    ("1.101 pesos", "mil ciento un pesos"),
    ("8.743 pesos", "ocho mil setecientos cuarenta y tres pesos"),
    ("22.330 pesos", "veintidós mil trescientos treinta pesos"),
    ("40.983 pesos", "cuarenta mil novecientos ochenta y tres pesos"),
)
for source, expected in dora_continuous_cases:
    actual = normalize_for_kokoro_dora(source)
    if actual != expected:
        raise AssertionError(
            f"Dora/Kokoro debe conservar Speech V5 continuo: "
            f"{source!r} -> {actual!r}; esperado {expected!r}"
        )
    if "\n" in actual:
        raise AssertionError(
            f"Dora/Kokoro no debe introducir saltos de línea: {source!r}"
        )

# Regresión Portada: cada cifra debe permanecer completa dentro de un segmento
# corto de Dora, en vez de quedar expuesta al chunking de un briefing completo.
longform_source = (
    "El euro se ubicó en 1.081 pesos.\n\n"
    "La UF vigente alcanza los 40.999 pesos."
)
longform_expected = [
    "El euro se ubicó en mil ochenta y un pesos.",
    "La UF vigente alcanza los cuarenta mil novecientos noventa y nueve pesos.",
]
longform_actual = normalize_dora_longform_paragraphs(longform_source)
if longform_actual != longform_expected:
    raise AssertionError(
        f"Portada Dora debe preservar cifras completas por párrafo: "
        f"{longform_actual!r}; esperado {longform_expected!r}"
    )

international_opening = (
    "ATLAS NEWS. Análisis internacional del jueves 24 de septiembre de 2026. "
    "La frágil logística petrolera del Golfo, la cumbre entre Estados Unidos y China "
    "y nuevas señales de actividad resistente mantienen abierto un escenario de inflación. "
    "La adaptación logística saudí sostiene parte de los flujos, pero la falta de avances "
    "entre Estados Unidos e Irán mantiene elevado el riesgo energético."
)
international_sentences = split_dora_sentences(international_opening)
if len(international_sentences) != 4:
    raise AssertionError(
        "Dora Internacional debe recibir la apertura separada en cuatro oraciones."
    )
if any(sentence.count("Estados Unidos") > 1 for sentence in international_sentences):
    raise AssertionError(
        "Cada oración de Dora Internacional debe aislar las menciones a Estados Unidos."
    )
check(
    "El dólar observado quedó en $913,86.",
    "El dólar observado quedó en novecientos trece coma ochenta y seis pesos.",
)
check(
    "El IPC fue 3,20%.",
    "El índice de precios al consumidor fue tres coma dos por ciento.",
)
check(
    "La Fed elevó el rango a 3,75%-4,00%.",
    "La Reserva Federal elevó el rango a tres coma setenta y cinco a cuatro por ciento.",
)

if not is_question("¿Qué significa esto?"):
    raise AssertionError("No se detectó una pregunta explícita.")
if is_question("Esto es una afirmación."):
    raise AssertionError("Se clasificó una afirmación como pregunta.")

# Contrato de promoción Ruta B: sólo Portada usa fonemas directos.
scripts_dir = Path(__file__).resolve().parent
generator_source = (scripts_dir / "generate-audio-v2.py").read_text(encoding="utf-8")
planner_source = (scripts_dir / "prepare-audio-v2.mjs").read_text(encoding="utf-8")

required_generator_fragments = (
    "COVER_RENDER_VERSION = 3",
    "def synthesize_cover_dora_sentence(",
    "speech_text = normalize_for_speech(text, reference_date)",
    "phonemes, _ = pipeline.g2p(speech_text)",
    "pipeline.generate_from_tokens(",
    "for phonemes in split_cover_phonemes(phonemes):",
    "tokens=phonemes",
    "voice=\"ef_dora\"",
    "synthesize_cover_dora_sentence(",
)
for fragment in required_generator_fragments:
    if fragment not in generator_source:
        raise AssertionError(
            f"Ruta B de Portada incompleta en generate-audio-v2.py: {fragment!r}"
        )

if generator_source.count("generate_from_tokens(") != 1:
    raise AssertionError(
        "generate_from_tokens debe permanecer exclusivo de la ruta B de Portada."
    )

if "const COVER_RENDER_VERSION = 3;" not in planner_source:
    raise AssertionError(
        "prepare-audio-v2.mjs debe forzar una regeneración con coverRenderVersion 3."
    )

# Exercise the actual pure helper without importing the audio runtime or models.
generator_ast = ast.parse(generator_source)
split_function = next(
    node for node in generator_ast.body
    if isinstance(node, ast.FunctionDef) and node.name == "split_cover_phonemes"
)
split_scope = {"re": re}
exec(compile(ast.Module(body=[split_function], type_ignores=[]), str(scripts_dir / "generate-audio-v2.py"), "exec"), split_scope)
split_cover_phonemes = split_scope["split_cover_phonemes"]

# Preserve the original path for sentences already accepted by Kokoro.
for size in (1, 480, 510):
    short = "a" * size
    assert split_cover_phonemes(short) == [short]

# Exact observed failure: 526 phonetic characters, with a safe word boundary.
observed = "a" * 260 + " " + "b" * 265
assert len(observed) == 526
cases = (
    "a" * 480 + " " + "b" * 30,
    observed,
    " ".join(["a" * 75] * 30),
    "a" * 260 + ", " + "b" * 220 + " c" * 50,
    "a" * 500 + " " + "b" * 30,
)
for phonemes in cases:
    segments = split_cover_phonemes(phonemes)
    assert len(segments) > 1
    assert all(0 < len(segment) <= 510 for segment in segments)
    assert " ".join(segments) == phonemes, "No phoneme may be lost or repeated."

# Prefer a comma over a later, arbitrary word boundary.
assert split_cover_phonemes(cases[3])[0].endswith(",")

# An impossible single word fails closed, rather than truncating speech.
try:
    split_cover_phonemes("a" * 526)
except RuntimeError:
    pass
else:
    raise AssertionError("Unsafe splitting of an unbroken phonetic word.")

print("Audio speech V5 + Lexicon V4: golden tests OK; direct phoneme limit regressions OK")
