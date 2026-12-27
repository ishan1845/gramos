import json
import os
from typing import Dict, Optional, Tuple

from dotenv import load_dotenv

import rules

load_dotenv()


def has_api_key() -> bool:
    return bool(os.getenv("GEMINI_API_KEY", "").strip())


def get_model_name() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"


def extract_fields(
    text: str, lang: str = "en", existing: Optional[Dict[str, str]] = None
) -> Tuple[Dict[str, str], bool]:
    """
    Returns (extracted_fields_dict, offline_mode).
    Always masks 12-digit numbers before sending to Gemini or saving.
    Falls back to keyword rules if no API key or on any error.
    """
    masked = rules.mask_sensitive(text)
    fallback = rules.extract_fields_rules(masked, lang)

    if not has_api_key():
        return fallback, True

    try:
        from google import genai

        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY", "").strip())
        prompt = (
            "Extract grievance fields from the villager's message into JSON with keys: "
            "name, village, ward, problem, department, priority. "
            f"Allowed departments: {rules.VALID_DEPARTMENTS}. "
            "Allowed priority: ['Normal', 'High']. "
            "Convert any Gujarati digits in ward to ASCII digits. "
            "Never ask for or output Aadhaar or 12-digit numbers. "
            "If a field is not mentioned, return empty string for it. "
            f"Language: {lang}. "
            f"Existing known fields: {json.dumps(existing or {}, ensure_ascii=False)}. "
            f"Message: {masked}\n"
            "Return ONLY valid JSON."
        )
        resp = client.models.generate_content(
            model=get_model_name(),
            contents=prompt,
        )
        raw = (resp.text or "").strip()
        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.startswith("json"):
                raw = raw[4:].strip()
        data = json.loads(raw)
        dept = data.get("department", fallback["department"])
        if dept not in rules.VALID_DEPARTMENTS:
            dept = fallback["department"]
        prio = data.get("priority", fallback["priority"])
        if prio not in ("Normal", "High"):
            prio = "Normal"
        result = {
            "name": rules.mask_sensitive(str(data.get("name", "") or "")).strip(),
            "village": rules.mask_sensitive(str(data.get("village", "") or "")).strip(),
            "ward": rules.normalize_ward(str(data.get("ward", "") or "")),
            "problem": rules.mask_sensitive(str(data.get("problem", "") or masked)).strip(),
            "department": dept,
            "priority": prio,
        }
        return result, False
    except Exception:
        return fallback, True


def transcribe_audio(wav_bytes: bytes, lang: str = "en") -> Tuple[str, bool]:
    """
    Transcribe 16 kHz mono WAV audio using Gemini.
    Returns (transcript, offline_mode). Masks 12-digit numbers in transcript.
    """
    if not wav_bytes or not has_api_key():
        return "", True

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY", "").strip())
        lang_label = "Gujarati" if lang == "gu" else "English"
        prompt = (
            f"Transcribe this villager's spoken grievance in {lang_label}. "
            "Return ONLY the transcribed text, with no extra commentary."
        )
        resp = client.models.generate_content(
            model=get_model_name(),
            contents=[
                prompt,
                types.Part.from_bytes(data=wav_bytes, mime_type="audio/wav"),
            ],
        )
        text = rules.mask_sensitive((resp.text or "").strip())
        return text, False
    except Exception:
        return "", True
