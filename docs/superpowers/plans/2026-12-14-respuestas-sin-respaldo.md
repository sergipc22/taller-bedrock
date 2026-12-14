# Respuestas sin respaldo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Que el alumno nunca vea ni el marcador `SIN_RESPALDO:` a mitad de la respuesta ni la frase fija de Bedrock en inglés.

**Architecture:** Limpieza en el backend: se amplía `app/backend/taller/prompt.py` y se aplica en `app/backend/taller/bedrock.py`, justo después de leer la respuesta de RetrieveAndGenerate.

**Tech Stack:** Python 3.12, FastAPI, boto3 con `botocore.stub.Stubber`, pytest con `uv run pytest`.

**Spec:** docs/superpowers/specs/2026-12-14-respuestas-sin-respaldo-design.md

## Global Constraints

- Textos de la interfaz y comentarios en castellano.
- Texto de sustitución, exacto: `Ninguno de los fragmentos recuperados responde a la pregunta.`
- Frase de Bedrock que se reconoce: `The model cannot find sufficient information to answer the question`, sin distinguir mayúsculas, con o sin punto final, ignorando los espacios de los lados.
- Los tests no tocan AWS: solo el `Stubber` que ya usa `tests/app/test_bedrock.py`. La guarda de `tests/test_guard.py` sigue activa.
- No se cambia el frontend ni el texto del prompt.

## Review Focus

- El marcador tras un salto de línea («…días.\n\nSIN_RESPALDO: …»): se conservan los saltos y el texto que sigue.
- Una respuesta con respaldo que contenga la frase inglesa no se sustituye: solo se sustituye si no tiene respaldo.
- Las marcas de las fuentes tienen que seguir encontrándose: cada texto de `supports` limpiado aparece literal dentro de la respuesta limpiada.

---

### Task 1: Limpiar marcador interno y traducir la frase de Bedrock

**Files:**
- Modify: `app/backend/taller/prompt.py`
- Modify: `app/backend/taller/bedrock.py:107-109`
- Test: `tests/app/test_prompt.py`, `tests/app/test_bedrock.py`

**Interfaces:**
- Produces, en `taller.prompt`:
  - `NO_INFO_TEXT = "Ninguno de los fragmentos recuperados responde a la pregunta."`;
  - `remove_inner_marker(text: str) -> str`: quita cada `NO_INFO_MARKER` y los espacios o tabuladores que lo siguen. No toca los saltos de línea ni deja dos espacios seguidos donde estaba;
  - `is_bedrock_no_info(text: str) -> bool`;
  - `strip_no_info_marker(answer: str) -> tuple[str, bool]`: si el marcador va al principio, se comporta como antes; si no, devuelve `(remove_inner_marker(answer), False)`.
- En `bedrock.ask`:
  - si la respuesta no tiene respaldo (`grounded` False) e `is_bedrock_no_info(text)`, `answer = NO_INFO_TEXT`;
  - cada texto de `citation["supports"]` pasa por `remove_inner_marker`.

- [ ] **Step 1: Write the failing tests**

En `tests/app/test_prompt.py`, cambia la segunda aserción de `test_strip_marker_only_at_start` y añade:

```python
def test_strip_marker_only_at_start():
    assert strip_no_info_marker("  SIN_RESPALDO: No lo sé.") == ("No lo sé.", True)
    assert strip_no_info_marker("Respuesta con SIN_RESPALDO: dentro") == ("Respuesta con dentro", False)


def test_inner_marker_is_removed_keeping_explanation():
    assert strip_no_info_marker("Son 15 días. SIN_RESPALDO: No consta lo del ordenador.") == (
        "Son 15 días. No consta lo del ordenador.",
        False,
    )
    assert strip_no_info_marker("Son 15 días.\n\nSIN_RESPALDO: No consta.") == ("Son 15 días.\n\nNo consta.", False)


def test_bedrock_no_info_sentence_is_recognised():
    assert is_bedrock_no_info("The model cannot find sufficient information to answer the question.")
    assert is_bedrock_no_info("  the model cannot find sufficient information to answer the question \n")
    assert not is_bedrock_no_info("Son 15 días.")
```

En `tests/app/test_bedrock.py` (importa `NO_INFO_TEXT`):

```python
def test_bedrock_english_no_info_is_translated(runtime):
    runtime.stubber.add_response(
        "retrieve_and_generate",
        generate_response("The model cannot find sufficient information to answer the question.", cited=False),
    )
    runtime.stubber.add_response("retrieve", retrieve_response(0.1))
    result = call(runtime)
    assert result.grounded is False
    assert result.answer == NO_INFO_TEXT


def test_grounded_answer_is_never_translated(runtime):
    text = "The model cannot find sufficient information to answer the question."
    runtime.stubber.add_response("retrieve_and_generate", generate_response(text))
    runtime.stubber.add_response("retrieve", retrieve_response(0.5))
    result = call(runtime)
    assert result.grounded is True
    assert result.answer == text


def test_inner_marker_keeps_grounding_and_clean_supports(runtime):
    raw = "Se suspende el préstamo. SIN_RESPALDO: No consta lo del ordenador."
    runtime.stubber.add_response("retrieve_and_generate", generate_response(raw))
    runtime.stubber.add_response("retrieve", retrieve_response(0.5))
    result = call(runtime)
    clean = "Se suspende el préstamo. No consta lo del ordenador."
    assert result.grounded is True
    assert result.answer == clean
    assert result.citations[0]["supports"] == [clean]
    assert all(s in result.answer for c in result.citations for s in c["supports"])
```

(Si `call` y `retrieve_response` tienen otra firma, adapta solo la llamada; las aserciones no cambian).

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/app/test_prompt.py tests/app/test_bedrock.py -q`
Expected: FAIL (ImportError de `is_bedrock_no_info` / `NO_INFO_TEXT`).

- [ ] **Step 3: Implement in `prompt.py` and `bedrock.py`** según el bloque Interfaces.

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -q`
Expected: todo en verde, también la guarda.

- [ ] **Step 5: Commit**

```bash
git add app/backend/taller/prompt.py app/backend/taller/bedrock.py tests/app/test_prompt.py tests/app/test_bedrock.py
git commit -m "fix: sin marcador interno ni frase de Bedrock en inglés en las respuestas"
```
