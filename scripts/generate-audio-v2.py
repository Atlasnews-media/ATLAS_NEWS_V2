import gc
import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline

from audio_alexc import (
    CHATTERBOX_ENGINE,
    PROFILE as ALEXC_PROFILE,
    VOICE_PROFILE_VERSION,
    synthesize_alexc,
)
from audio_question_prosody import raise_terminal_pitch
from audio_waveform import peaks_path_for_audio, write_waveform_sidecar
from audio_speech import (
    LEXICON_REVISION,
    LEXICON_VERSION,
    SPEECH_NORMALIZER_VERSION,
    is_question,
    normalize_for_kokoro_dora,
    normalize_for_speech,
    split_dora_sentences,
)

PLAN_PATH = Path(os.environ["ATLAS_AUDIO_V2_PLAN"])
PUBLIC_DIR = Path(os.environ["ATLAS_PUBLIC_REPO_DIR"])
SAMPLE_RATE = 24_000
TURN_PAUSE_SECONDS = float(
    ALEXC_PROFILE.get("dialogue", {}).get("statementPauseSeconds", 0.34)
)
QUESTION_TURN_PAUSE_SECONDS = float(
    ALEXC_PROFILE.get("dialogue", {}).get("questionPauseSeconds", 0.40)
)
QUESTION_SPEED = float(os.environ.get("ATLAS_AUDIO_QUESTION_SPEED", "0.92"))
QUESTION_TAIL_SECONDS = 0.65
QUESTION_TAIL_GAIN = 1.12
QUESTION_PITCH_SEMITONES = float(
    os.environ.get("ATLAS_AUDIO_QUESTION_PITCH_SEMITONES", "1.5")
)
QUESTION_PITCH_TAIL_SECONDS = float(
    os.environ.get("ATLAS_AUDIO_QUESTION_PITCH_TAIL_SECONDS", "0.65")
)
QUESTION_PITCH_CROSSFADE_SECONDS = float(
    os.environ.get("ATLAS_AUDIO_QUESTION_PITCH_CROSSFADE_SECONDS", "0.10")
)
MIN_AUDIO_BYTES = 10_000
MIN_DURATION_SECONDS = 5.0
QUESTION_PROSODY_VERSION = 2
COVER_RENDER_VERSION = 3
COVER_SENTENCE_PAUSE_SECONDS = 0.08
COVER_PARAGRAPH_PAUSE_SECONDS = 0.22
INTERNATIONAL_DORA_RENDER_VERSION = 2
DORA_DIALOGUE_SENTENCE_PAUSE_SECONDS = 0.10
ALEXC_DIALOGUE_RHYTHM_VERSION = 2
ALEXC_SENTENCE_PAUSE_SECONDS = 0.55
FALLBACK_PROFILE_VERSION = f"{VOICE_PROFILE_VERSION}-fallback-kokoro"

DIALOGUE_VOICES = {
    "VOZ 1": ("ef_dora", "e"),
    "VOZ 2": ("em_alex", "e"),
}

pipelines = {}


def pipeline_for(lang_code: str):
    return pipelines.setdefault(lang_code, KPipeline(lang_code=lang_code))


def synthesize(
    text: str,
    voice: str,
    lang_code: str = "e",
    reference_date: str | None = None,
    speed_override: float | None = None,
) -> np.ndarray:
    chunks = []
    pipeline = pipeline_for(lang_code)
    speech_text = (
        normalize_for_kokoro_dora(text, reference_date)
        if voice == "ef_dora"
        else normalize_for_speech(text, reference_date)
    )
    speed = (
        speed_override
        if speed_override is not None
        else float(os.environ.get("ATLAS_AUDIO_SPEED", "1.0"))
    )
    for _, _, audio in pipeline(
        speech_text,
        voice=voice,
        speed=speed,
        split_pattern=r"\n+",
    ):
        if audio is None:
            continue
        array = np.asarray(audio, dtype=np.float32).reshape(-1)
        if array.size:
            chunks.append(array)
    if not chunks:
        raise RuntimeError(f"Kokoro no devolvió audio para {voice}.")
    return np.concatenate(chunks)


def split_cover_phonemes(phonemes: str) -> list[str]:
    """Keep valid sentences intact; bound direct Kokoro input at word boundaries."""
    hard_limit = 510
    preferred_limit = 480
    if len(phonemes) <= hard_limit:
        return [phonemes]

    chunks = []
    remaining = phonemes
    while len(remaining) > hard_limit:
        boundaries = [
            match.start()
            for match in re.finditer(r"\s+", remaining)
            if 0 < match.start() <= preferred_limit
        ]
        # Prefer a natural clause boundary without producing tiny fragments.
        clause_boundaries = [
            pos for pos in boundaries
            if pos >= preferred_limit // 2 and remaining[pos - 1] in ",;:—.!?"
        ]
        if clause_boundaries:
            cut = clause_boundaries[-1]
        elif boundaries:
            cut = boundaries[-1]
        else:
            # A single very long word cannot be safely cut into arbitrary phonemes.
            # Use the remaining legal window if it contains a word boundary.
            boundary = re.search(r"\s+", remaining[preferred_limit:hard_limit + 1])
            if boundary is None:
                raise RuntimeError("Portada Dora: no safe phoneme boundary within 510 tokens.")
            cut = preferred_limit + boundary.start()

        chunks.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()

    if remaining:
        chunks.append(remaining)
    if not chunks or any(not chunk or len(chunk) > hard_limit for chunk in chunks):
        raise RuntimeError("Portada Dora: invalid phoneme segmentation.")
    return chunks


def synthesize_cover_dora_sentence(
    text: str,
    reference_date: str,
) -> np.ndarray:
    """Ruta B validada en LAB: Speech V5 -> G2P baseline -> Kokoro."""
    pipeline = pipeline_for("e")
    speech_text = normalize_for_speech(text, reference_date)
    phonemes, _ = pipeline.g2p(speech_text)
    if not phonemes:
        raise RuntimeError("G2P no devolvió fonemas para Portada Dora.")

    speed = float(os.environ.get("ATLAS_AUDIO_SPEED", "1.0"))
    chunks = []
    for phonemes in split_cover_phonemes(phonemes):
        for result in pipeline.generate_from_tokens(
            tokens=phonemes,
            voice="ef_dora",
            speed=speed,
        ):
            audio = result.audio
            if audio is None:
                continue
            array = np.asarray(audio, dtype=np.float32).reshape(-1)
            if array.size:
                chunks.append(array)

    if not chunks:
        raise RuntimeError("Kokoro no devolvió audio para Portada Dora vía fonemas.")
    return np.concatenate(chunks)


def synthesize_cover_dora(text: str, reference_date: str) -> np.ndarray:
    """Renderiza Portada por oración usando la ruta B fonética validada en LAB."""
    paragraphs = [
        part.strip()
        for part in re.split(r"\n\s*\n+", str(text))
        if part.strip()
    ]
    if not paragraphs:
        raise RuntimeError("El guion de Portada no produjo párrafos para Dora.")

    sentence_pause = np.zeros(
        int(SAMPLE_RATE * COVER_SENTENCE_PAUSE_SECONDS), dtype=np.float32
    )
    paragraph_pause = np.zeros(
        int(SAMPLE_RATE * COVER_PARAGRAPH_PAUSE_SECONDS), dtype=np.float32
    )
    parts = []

    for paragraph_index, paragraph in enumerate(paragraphs):
        sentences = [
            sentence.strip()
            for sentence in re.split(
                r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡0-9])",
                paragraph,
            )
            if sentence.strip()
        ] or [paragraph]

        if paragraph_index:
            parts.append(paragraph_pause)

        for sentence_index, sentence in enumerate(sentences):
            if sentence_index:
                parts.append(sentence_pause)
            parts.append(
                synthesize_cover_dora_sentence(
                    sentence,
                    reference_date=reference_date,
                )
            )

    return np.concatenate(parts)


def parse_dialogue(text: str):
    turns = []
    current_speaker = None
    current_lines = []

    def flush():
        nonlocal current_speaker, current_lines
        if current_speaker and current_lines:
            content = " ".join(current_lines).strip()
            if content:
                turns.append((current_speaker, content))
        current_speaker = None
        current_lines = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = re.match(r"^(VOZ [12]):\s*(.+)$", line)
        if match:
            flush()
            current_speaker = match.group(1)
            current_lines = [match.group(2)]
        elif current_speaker:
            current_lines.append(line)
        else:
            raise RuntimeError(f"Línea sin hablante: {line[:80]}")

    flush()
    if not turns:
        raise RuntimeError("No se detectaron turnos de diálogo.")
    unknown = {speaker for speaker, _ in turns} - set(DIALOGUE_VOICES)
    if unknown:
        raise RuntimeError(f"Hablantes sin configurar: {sorted(unknown)}")
    return turns


def emphasize_question_tail(samples: np.ndarray) -> np.ndarray:
    if samples.size == 0:
        return samples
    output = samples.astype(np.float32, copy=True)
    tail_samples = min(
        output.size,
        int(SAMPLE_RATE * QUESTION_TAIL_SECONDS),
    )
    if tail_samples <= 1:
        return output
    ramp = np.linspace(1.0, QUESTION_TAIL_GAIN, tail_samples, dtype=np.float32)
    output[-tail_samples:] *= ramp
    peak = float(np.max(np.abs(output)))
    if peak > 0.99:
        output *= 0.99 / peak
    return output


def synthesize_dora_sentences(text: str, reference_date: str) -> np.ndarray:
    """Sintetiza turnos de Dora por oración para evitar cortes internos de Kokoro."""
    sentences = split_dora_sentences(text)
    pause = np.zeros(
        int(SAMPLE_RATE * DORA_DIALOGUE_SENTENCE_PAUSE_SECONDS),
        dtype=np.float32,
    )
    parts = []
    for index, sentence in enumerate(sentences):
        if index:
            parts.append(pause)
        parts.append(
            synthesize(
                sentence,
                "ef_dora",
                "e",
                reference_date=reference_date,
            )
        )
    return np.concatenate(parts)


def synthesize_dialogue_fallback(
    text: str,
    reference_date: str,
    segment_dora: bool = False,
) -> np.ndarray:
    """Ruta Kokoro histórica: sólo se usa si Alex C no puede generar."""
    turns = parse_dialogue(text)
    normal_silence = np.zeros(
        int(SAMPLE_RATE * TURN_PAUSE_SECONDS), dtype=np.float32
    )
    question_silence = np.zeros(
        int(SAMPLE_RATE * QUESTION_TURN_PAUSE_SECONDS), dtype=np.float32
    )
    parts = []
    previous_was_question = False

    for index, (speaker, content) in enumerate(turns):
        voice, lang_code = DIALOGUE_VOICES[speaker]
        alex_question = speaker == "VOZ 2" and is_question(content)
        if speaker == "VOZ 1" and segment_dora:
            samples = synthesize_dora_sentences(content, reference_date)
        else:
            samples = synthesize(
                content,
                voice,
                lang_code,
                reference_date=reference_date,
                speed_override=QUESTION_SPEED if alex_question else None,
            )
        if alex_question:
            samples = emphasize_question_tail(samples)
            samples = raise_terminal_pitch(
                samples,
                SAMPLE_RATE,
                semitones=QUESTION_PITCH_SEMITONES,
                tail_seconds=QUESTION_PITCH_TAIL_SECONDS,
                crossfade_seconds=QUESTION_PITCH_CROSSFADE_SECONDS,
            )
        if index:
            parts.append(question_silence if previous_was_question else normal_silence)
        parts.append(samples)
        previous_was_question = is_question(content)

    return np.concatenate(parts)


def split_alexc_sentences(text: str) -> list[str]:
    """Segmenta Alex C en frases cortas sin alterar la ortografía."""
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡])", text)
        if sentence.strip()
    ]
    return sentences or [text.strip()]


def synthesize_alexc_sentences(
    text: str,
    reference_date: str,
    seed_base: int,
) -> tuple[np.ndarray, int]:
    """Sintetiza cada frase de Alex C por separado con micro-pausas aprobadas."""
    sentences = split_alexc_sentences(text)
    pause = np.zeros(
        int(SAMPLE_RATE * ALEXC_SENTENCE_PAUSE_SECONDS),
        dtype=np.float32,
    )
    parts = []

    for index, sentence in enumerate(sentences):
        if index:
            parts.append(pause)
        parts.append(
            synthesize_alexc(
                sentence,
                PUBLIC_DIR,
                reference_date,
                seed_base + index,
                long_form=False,
            )
        )

    return np.concatenate(parts), len(sentences)


def synthesize_dialogue_alexc(
    text: str,
    reference_date: str,
    seed_base: int,
    segment_dora: bool = False,
) -> np.ndarray:
    """Dora permanece en Kokoro; Alex C se genera por frases cortas."""
    turns = parse_dialogue(text)
    normal_silence = np.zeros(
        int(SAMPLE_RATE * TURN_PAUSE_SECONDS), dtype=np.float32
    )
    question_silence = np.zeros(
        int(SAMPLE_RATE * QUESTION_TURN_PAUSE_SECONDS), dtype=np.float32
    )
    parts = []
    previous_was_question = False
    alex_index = 0

    for index, (speaker, content) in enumerate(turns):
        if speaker == "VOZ 1":
            samples = (
                synthesize_dora_sentences(content, reference_date)
                if segment_dora
                else synthesize(
                    content,
                    "ef_dora",
                    "e",
                    reference_date=reference_date,
                )
            )
        else:
            samples, sentence_count = synthesize_alexc_sentences(
                content,
                reference_date,
                seed_base + alex_index,
            )
            alex_index += sentence_count

        if index:
            parts.append(question_silence if previous_was_question else normal_silence)
        parts.append(samples)
        previous_was_question = is_question(content)

    return np.concatenate(parts)


def write_mp3(output_path: Path, samples: np.ndarray):
    wav_path = output_path.with_suffix(".wav")
    sf.write(wav_path, samples, SAMPLE_RATE)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(wav_path),
            "-codec:a",
            "libmp3lame",
            "-b:a",
            "96k",
            str(output_path),
        ],
        check=True,
    )
    wav_path.unlink(missing_ok=True)


def probe_mp3(path: Path):
    if not path.exists() or path.stat().st_size < MIN_AUDIO_BYTES:
        raise RuntimeError(f"MP3 inválido o demasiado pequeño: {path.name}")
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    duration = float(result.stdout.strip())
    if duration < MIN_DURATION_SECONDS:
        raise RuntimeError(f"Duración inválida para {path.name}: {duration:.1f}s")
    return round(duration, 1), path.stat().st_size


def duration_label(seconds: float):
    return f"{max(1, round(seconds / 60))} min"


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def generate_analysis_samples(section: str, script: str, reference_date: str):
    """Genera con Alex C; cualquier fallo cae a la ruta Kokoro conocida."""
    try:
        if section == "international":
            samples = synthesize_dialogue_alexc(
                script,
                reference_date,
                seed_base=5100,
                segment_dora=True,
            )
            metadata = {
                "engine": f"Kokoro-82M + {CHATTERBOX_ENGINE}",
                "voiceProfileVersion": VOICE_PROFILE_VERSION,
                "voices": {
                    "host": "ef_dora",
                    "analyst": VOICE_PROFILE_VERSION,
                },
                "roles": {
                    "host": "VOZ 1",
                    "analyst": "VOZ 2",
                },
                "questionProsodyVersion": 0,
                "dialogueRhythmVersion": ALEXC_DIALOGUE_RHYTHM_VERSION,
                "doraRenderVersion": INTERNATIONAL_DORA_RENDER_VERSION,
                "fallbackUsed": False,
            }
        else:
            seed_base = 6100 if section == "national" else 7100
            samples = synthesize_dialogue_alexc(
                script,
                reference_date,
                seed_base=seed_base,
            )
            metadata = {
                "engine": f"Kokoro-82M + {CHATTERBOX_ENGINE}",
                "voiceProfileVersion": VOICE_PROFILE_VERSION,
                "voices": {
                    "voice1": "ef_dora",
                    "voice2": VOICE_PROFILE_VERSION,
                },
                "questionProsodyVersion": 0,
                "dialogueRhythmVersion": ALEXC_DIALOGUE_RHYTHM_VERSION,
                "fallbackUsed": False,
            }
        return samples, metadata
    except Exception as alexc_exc:
        print(
            f"Audio V2 {section}: Alex C no disponible; "
            f"activando fallback Kokoro · {alexc_exc}"
        )
        if section == "international":
            samples = synthesize_dialogue_fallback(
                script,
                reference_date=reference_date,
                segment_dora=True,
            )
            metadata = {
                "engine": "Kokoro-82M",
                "voiceProfileVersion": FALLBACK_PROFILE_VERSION,
                "voices": {
                    "host": "ef_dora",
                    "analyst": "em_alex",
                },
                "roles": {
                    "host": "VOZ 1",
                    "analyst": "VOZ 2",
                },
                "questionProsodyVersion": QUESTION_PROSODY_VERSION,
                "dialogueRhythmVersion": ALEXC_DIALOGUE_RHYTHM_VERSION,
                "doraRenderVersion": INTERNATIONAL_DORA_RENDER_VERSION,
                "fallbackUsed": True,
                "fallbackReason": str(alexc_exc)[:200],
            }
        else:
            samples = synthesize_dialogue_fallback(
                script,
                reference_date=reference_date,
            )
            metadata = {
                "engine": "Kokoro-82M",
                "voiceProfileVersion": FALLBACK_PROFILE_VERSION,
                "voices": {
                    "voice1": "ef_dora",
                    "voice2": "em_alex",
                },
                "questionProsodyVersion": QUESTION_PROSODY_VERSION,
                "fallbackUsed": True,
                "fallbackReason": str(alexc_exc)[:200],
            }
        return samples, metadata


plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
if not plan.get("needsGeneration"):
    print("Audio V2 omitido: no hay síntesis pendiente.")
    raise SystemExit(0)
if (
    plan.get("lexiconVersion") != LEXICON_VERSION
    or plan.get("lexiconRevision") != LEXICON_REVISION
    or plan.get("speechNormalizerVersion") != SPEECH_NORMALIZER_VERSION
    or plan.get("voiceProfileVersion") != VOICE_PROFILE_VERSION
    or plan.get("dialogueRhythmVersion") != ALEXC_DIALOGUE_RHYTHM_VERSION
):
    raise RuntimeError(
        "El plan de Audio V2 no coincide con Lexicon V3, Speech V5 o Alex C."
    )

audio_dir = PUBLIC_DIR / "audio"
audio_dir.mkdir(parents=True, exist_ok=True)
existing_analysis = read_json(audio_dir / "analysis-latest.json") or {
    "schemaVersion": 1
}
now = datetime.now(timezone.utc).isoformat()
date = str(plan["date"])
source_commit = os.environ.get("ATLAS_SOURCE_SHA") or os.environ.get("GITHUB_SHA")

with tempfile.TemporaryDirectory(prefix="atlas-audio-v2-") as temp_dir_name:
    temp_dir = Path(temp_dir_name)
    staged_files = []

    cover_product = plan["products"]["cover"]
    cover_metadata = None
    if cover_product.get("needsGeneration"):
        cover_plan = cover_product["plan"]
        cover_text = str(cover_plan.get("script") or "").strip()
        if not cover_text:
            raise RuntimeError("El guion de Portada está vacío.")
        cover_voice = str(cover_plan.get("voice") or "ef_dora")
        if cover_voice == "ef_dora":
            samples = synthesize_cover_dora(cover_text, reference_date=date)
        else:
            samples = synthesize(
                cover_text,
                cover_voice,
                "e",
                reference_date=date,
            )
        cover_filename = f"{date}-resumen-diario.mp3"
        cover_temp = temp_dir / cover_filename
        write_mp3(cover_temp, samples)
        duration, size_bytes = probe_mp3(cover_temp)
        cover_public_path = f"/audio/{cover_filename}"
        cover_peaks_public_path = peaks_path_for_audio(cover_public_path)
        cover_peaks_temp = temp_dir / Path(cover_peaks_public_path).name
        write_waveform_sidecar(
            cover_temp,
            cover_public_path,
            duration,
            cover_peaks_temp,
        )
        staged_files.append((cover_temp, audio_dir / cover_filename))
        staged_files.append(
            (
                cover_peaks_temp,
                PUBLIC_DIR / cover_peaks_public_path.lstrip("/"),
            )
        )
        cover_metadata = {
            "schemaVersion": 1,
            "scriptVersion": cover_plan.get("scriptVersion", 1),
            "speechNormalizerVersion": SPEECH_NORMALIZER_VERSION,
            "lexiconVersion": LEXICON_VERSION,
            "lexiconRevision": LEXICON_REVISION,
            "questionProsodyVersion": QUESTION_PROSODY_VERSION,
            "coverRenderVersion": COVER_RENDER_VERSION,
            "status": "published",
            "date": date,
            "title": cover_plan["title"],
            "summary": cover_plan["summary"],
            "path": cover_public_path,
            "durationSeconds": duration,
            "durationLabel": duration_label(duration),
            "bytes": size_bytes,
            "generatedAt": now,
            "engine": cover_plan.get("engine", "Kokoro-82M"),
            "voice": cover_voice,
            "language": "es",
            "completeness": cover_plan.get("completeness", 1),
            "sourceIds": cover_plan["sourceIds"],
            "sourceCommit": source_commit,
        }
    elif cover_product.get("needsPeaks"):
        existing_path = str(cover_product.get("existingPath") or "")
        if not existing_path.startswith("/audio/") or not existing_path.endswith(".mp3"):
            raise RuntimeError("Audio de Portada vigente inválido para backfill de peaks.")
        existing_mp3 = PUBLIC_DIR / existing_path.lstrip("/")
        duration = float(
            cover_product.get("existingDurationSeconds")
            or probe_mp3(existing_mp3)[0]
        )
        peaks_public_path = peaks_path_for_audio(existing_path)
        peaks_temp = temp_dir / Path(peaks_public_path).name
        write_waveform_sidecar(
            existing_mp3,
            existing_path,
            duration,
            peaks_temp,
        )
        staged_files.append(
            (
                peaks_temp,
                PUBLIC_DIR / peaks_public_path.lstrip("/"),
            )
        )

    # Portada nunca necesita Chatterbox; libera referencias no utilizadas antes
    # de entrar a la generación de análisis.
    if cover_metadata is not None:
        pipelines.clear()
        gc.collect()

    analysis_manifest = {
        "schemaVersion": 1,
        "date": date,
        "generatedAt": now,
        "sourceCommit": source_commit,
        "speechNormalizerVersion": SPEECH_NORMALIZER_VERSION,
        "lexiconVersion": LEXICON_VERSION,
        "lexiconRevision": LEXICON_REVISION,
        "voiceProfileTarget": VOICE_PROFILE_VERSION,
        "questionProsodyVersion": QUESTION_PROSODY_VERSION,
    }

    for section in ("international", "national", "markets"):
        product = plan["products"][section]
        existing = existing_analysis.get(section)

        if not product.get("sourceId"):
            analysis_manifest[section] = {
                "status": "unavailable",
                "sourceId": None,
                "reason": "source_missing",
            }
            continue

        if not product.get("needsGeneration"):
            if (
                existing
                and existing.get("status") == "published"
                and existing.get("sourceId") == product.get("sourceId")
                and existing.get("scriptHash") == product.get("scriptHash")
                and existing.get("speechNormalizerVersion") == SPEECH_NORMALIZER_VERSION
                and existing.get("lexiconVersion") == LEXICON_VERSION
                and existing.get("lexiconRevision") == LEXICON_REVISION
                and existing.get("voiceProfileVersion") == VOICE_PROFILE_VERSION
            ):
                analysis_manifest[section] = existing
            else:
                analysis_manifest[section] = {
                    "status": "unavailable",
                    "sourceId": product.get("sourceId"),
                    "reason": product.get("unavailableReason") or "not_generated",
                    "scriptVersion": product.get("scriptVersion"),
                    "scriptHash": product.get("scriptHash"),
                }
            continue

        try:
            if section == "markets" and plan.get("simulateMarketsFailure"):
                raise RuntimeError("Fallo de Mercados simulado por prueba de aislamiento.")

            script = str(product.get("script") or "").strip()
            if not script:
                raise RuntimeError(f"Guion {section} vacío.")

            samples, voice_metadata = generate_analysis_samples(
                section,
                script,
                reference_date=date,
            )

            filename = f"{date}-{section}-analysis.mp3"
            temp_path = temp_dir / filename
            write_mp3(temp_path, samples)
            duration, size_bytes = probe_mp3(temp_path)
            staged_files.append((temp_path, audio_dir / filename))
            entry = {
                "status": "published",
                "sourceId": product["sourceId"],
                "path": f"/audio/{filename}",
                "durationSeconds": duration,
                "durationLabel": duration_label(duration),
                "bytes": size_bytes,
                "scriptVersion": product["scriptVersion"],
                "scriptHash": product["scriptHash"],
                "speechNormalizerVersion": SPEECH_NORMALIZER_VERSION,
                "lexiconVersion": LEXICON_VERSION,
                "lexiconRevision": LEXICON_REVISION,
                "language": "es",
                **voice_metadata,
            }
            analysis_manifest[section] = entry
        except Exception as exc:
            analysis_manifest[section] = {
                "status": "unavailable",
                "sourceId": product.get("sourceId"),
                "reason": "generation_failed",
                "error": str(exc)[:240],
                "scriptVersion": product.get("scriptVersion"),
                "scriptHash": product.get("scriptHash"),
                "speechNormalizerVersion": SPEECH_NORMALIZER_VERSION,
                "lexiconVersion": LEXICON_VERSION,
                "lexiconRevision": LEXICON_REVISION,
                "voiceProfileVersion": FALLBACK_PROFILE_VERSION,
            }
            print(f"Audio V2 {section}: unavailable · {exc}")

    # Atomic publication boundary: no public file is mutated before this point.
    for source, destination in staged_files:
        shutil.copy2(source, destination)

    if cover_metadata is not None:
        (audio_dir / "latest.json").write_text(
            json.dumps(cover_metadata, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    (audio_dir / "analysis-latest.json").write_text(
        json.dumps(analysis_manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

print(
    "Audio V2 preparado: "
    f"portada={'nueva' if cover_metadata else ('peaks' if cover_product.get('needsPeaks') else 'conservada')}, "
    f"internacional={analysis_manifest['international']['status']}, "
    f"nacional={analysis_manifest['national']['status']}, "
    f"mercados={analysis_manifest['markets']['status']}."
)
