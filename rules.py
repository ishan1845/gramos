import re
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

IST = timezone(timedelta(hours=5, minutes=30))


def format_ist(iso_str: str) -> str:
    """Format an ISO timestamp in IST like '27 Dec, 3:27 PM'."""
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        ist_dt = dt.astimezone(IST)
        hour = ist_dt.hour % 12 or 12
        ampm = "AM" if ist_dt.hour < 12 else "PM"
        return f"{ist_dt.day} {ist_dt.strftime('%b')}, {hour}:{ist_dt.minute:02d} {ampm}"
    except ValueError:
        return iso_str


def deadline_label(deadline_iso: str, current_dt: datetime, status: str = "") -> str:
    """Return '2 days left', '1 day left', 'Due today', 'Overdue', or ''."""
    if not deadline_iso or status in ("Closed", "Resolved"):
        return ""
    try:
        dl = datetime.fromisoformat(deadline_iso)
        if dl.tzinfo is None:
            dl = dl.replace(tzinfo=timezone.utc)
        if current_dt.tzinfo is None:
            current_dt = current_dt.replace(tzinfo=timezone.utc)
        diff_sec = (dl - current_dt).total_seconds()
        if diff_sec < 0:
            return "Overdue"
        days = int(diff_sec // 86400)
        if days == 0:
            return "Due today"
        if days == 1:
            return "1 day left"
        return f"{days} days left"
    except ValueError:
        return ""


def detect_multiple_problems(text: str, lang: str = "en") -> List[Dict[str, str]]:
    """Detect if a single message mentions multiple distinct department problems."""
    lowered = (text or "").lower()
    extra_keywords = {
        "Sanitation": ["sewage", "sewer", "gutter", "ગટર", "કચરો", "garbage", "drain"],
        "Water": ["water", "pani", "પાણી", "ટાંકી", "નળ"],
        "Electricity": ["light", "power", "electric", "electricity", "વીજળી", "લાઈટ"],
        "Roads": ["road", "pothole", "રસ્તો", "ખાડા"],
    }
    labels_en = {
        "Water": "Water supply issue",
        "Electricity": "Electricity / street light issue",
        "Roads": "Road / pothole issue",
        "Sanitation": "Sewage / sanitation issue",
    }
    labels_gu = {
        "Water": "પાણીની સમસ્યા",
        "Electricity": "વીજળી / લાઈટની સમસ્યા",
        "Roads": "રસ્તા / ખાડાની સમસ્યા",
        "Sanitation": "ગટર / સફાઈની સમસ્યા",
    }
    found: List[Dict[str, str]] = []
    for dept in ["Water", "Sanitation", "Electricity", "Roads"]:
        kws = extra_keywords[dept]
        if any(kw in lowered for kw in kws):
            lbl = labels_gu[dept] if lang == "gu" else labels_en[dept]
            found.append({"department": dept, "label": lbl})
    return found if len(found) > 1 else []

DEPARTMENT_RULES: Dict[str, Dict] = {
    "Water": {"days": 2, "keywords": ["water", "pani", "પાણી", "ટાંકી", "નળ"]},
    "Electricity": {"days": 2, "keywords": ["light", "power", "વીજળી", "લાઈટ", "થાંભલો"]},
    "Roads": {"days": 7, "keywords": ["road", "pothole", "રસ્તો", "ખાડા"]},
    "Sanitation": {"days": 3, "keywords": ["garbage", "drain", "sewage", "sewer", "gutter", "કચરો", "ગટર", "સફાઈ"]},
    "General": {"days": 5, "keywords": []},
}

VALID_DEPARTMENTS = list(DEPARTMENT_RULES.keys())
REQUIRED_FIELDS = ["name", "village", "ward", "problem"]

STAGES = [
    "New",
    "Details Needed",
    "Ready to Submit",
    "Submitted",
    "In Progress",
    "Escalated",
    "Resolved",
    "Closed",
]

GUJARATI_DIGITS = str.maketrans("૦૧૨૩૪૫૬૭૮૯", "0123456789")

ESCALATION_TARGETS = {
    0: "None",
    1: "Taluka officer",
    2: "District officer",
}

VALID_RATINGS = ["Good", "Average", "Poor"]


def escalation_target(level: int) -> str:
    if level <= 0:
        return "None"
    if level == 1:
        return ESCALATION_TARGETS[1]
    return ESCALATION_TARGETS[2]


def is_court_or_rti(text: str) -> Optional[str]:
    """Return 'court' or 'rti' if text is about a court case or RTI, else None."""
    lowered = (text or "").lower()
    if re.search(r"\b(rti|right to information)\b", lowered) or "માહિતીનો અધિકાર" in lowered or "આરટીઆઈ" in lowered:
        return "rti"
    if (
        re.search(r"\b(court case|court|high court|supreme court|litigation|lawsuit)\b", lowered)
        or "કોર્ટ" in lowered
        or "અદાલત" in lowered
        or "કેસ ચાલે" in lowered
    ):
        return "court"
    return None


def out_of_scope_message(kind: str, lang: str = "en") -> str:
    if lang == "gu":
        if kind == "rti":
            return "RTI (માહિતીનો અધિકાર) માટે અલગ ચેનલ જરૂરી છે (જેમ કે RTI પોર્ટલ અથવા જાહેર માહિતી અધિકારી). GramOS આ અરજી સબમિટ કરી શકતું નથી."
        return "કોર્ટ કેસ / કાનૂની બાબતો માટે અલગ કાનૂની ચેનલ જરૂરી છે (જેમ કે વકીલ અથવા કાનૂની સહાય). GramOS આ અરજી સબમિટ કરી શકતું નથી."
    if kind == "rti":
        return "RTI (Right to Information) requests need a different channel (the RTI portal or Public Information Officer). GramOS cannot submit this."
    return "Court cases and legal disputes need a different channel (legal aid or the court system). GramOS cannot submit this."


def normalize_digits(text: str) -> str:
    return (text or "").translate(GUJARATI_DIGITS)


def normalize_ward(ward: str) -> str:
    if not ward:
        return ""
    cleaned = normalize_digits(str(ward)).strip()
    m = re.search(r"\d+", cleaned)
    return m.group(0) if m else cleaned


def mask_sensitive(text: str) -> str:
    """Mask any 12-digit number (with or without spaces/hyphens, ASCII or Gujarati digits)."""
    if not text:
        return ""
    # Match 12 digits (ASCII or Gujarati) optionally separated by single spaces or hyphens
    pattern = re.compile(r"(?<![0-9૦-૯])(?:[0-9૦-૯][\s\-]?){11}[0-9૦-૯](?![0-9૦-૯])")
    return pattern.sub("XXXX-XXXX-XXXX", text)


def infer_department(text: str) -> str:
    lowered = (text or "").lower()
    for dept, info in DEPARTMENT_RULES.items():
        if dept == "General":
            continue
        for kw in info["keywords"]:
            if kw in lowered:
                return dept
    return "General"


def compute_deadline(department: str, base_dt: datetime) -> str:
    dept = department if department in DEPARTMENT_RULES else "General"
    days = DEPARTMENT_RULES[dept]["days"]
    return (base_dt + timedelta(days=days)).isoformat()


def missing_fields(case: Dict) -> List[str]:
    return [f for f in REQUIRED_FIELDS if not str(case.get(f, "") or "").strip()]


def missing_field_question(field: str, lang: str = "en") -> str:
    gu = {
        "name": "તમારું નામ શું છે?",
        "village": "તમારા ગામનું નામ શું છે?",
        "ward": "તમારો વોર્ડ નંબર શું છે?",
        "problem": "તમારી સમસ્યા વિગતવાર જણાવો.",
    }
    en = {
        "name": "What is your name?",
        "village": "Which village are you from?",
        "ward": "What is your ward number?",
        "problem": "Please describe your problem.",
    }
    table = gu if lang == "gu" else en
    return table.get(field, table["problem"])


def extract_fields_rules(text: str, lang: str = "en") -> Dict[str, str]:
    masked = mask_sensitive(text).strip()
    norm = normalize_digits(masked)

    name = ""
    village = ""
    ward = ""

    # Ward extraction: "ward 3", "ward no. 4", "વોર્ડ ૩", "વોર્ડ નં 5"
    m_ward = re.search(
        r"(?:ward(?:\s*no\.?)?|વોર્ડ(?:\s*નં\.?)?)\s*[:\-]?\s*([0-9]+)",
        norm,
        re.IGNORECASE,
    )
    if m_ward:
        ward = m_ward.group(1)

    # Village extraction: "village Rampur", "from Rampur", "ગામ રામપુર"
    m_village = re.search(
        r"(?:village|ગામ)\s*[:\-]?\s*([A-Za-z\u0A80-\u0AFF]+(?:\s+[A-Za-z\u0A80-\u0AFF]+)?)",
        masked,
        re.IGNORECASE,
    )
    if m_village:
        village = m_village.group(1).strip(" .,")

    # Name extraction: "my name is Ramesh", "I am Ramesh", "મારું નામ રમેશ"
    m_name = re.search(
        r"(?:my name is|i am|name\s*[:\-]|મારું નામ|નામ\s*[:\-])\s*([A-Za-z\u0A80-\u0AFF]+(?:\s+[A-Za-z\u0A80-\u0AFF]+)?)",
        masked,
        re.IGNORECASE,
    )
    if m_name:
        name = m_name.group(1).strip(" .,")

    dept = infer_department(masked)
    priority = "High" if any(w in masked.lower() for w in ["urgent", "emergency", "તાત્કાલિક", "ભારે"]) else "Normal"

    return {
        "name": name,
        "village": village,
        "ward": normalize_ward(ward),
        "problem": masked,
        "department": dept,
        "priority": priority,
    }


def build_complaint_letter(case: Dict, history: List[Dict]) -> str:
    """Build a formal complaint letter draft in the case's language."""
    lang = case.get("lang", "en")
    level = int(case.get("escalation_level", 0) or 0)
    target = escalation_target(level)
    if lang == "gu":
        hist_lines = [
            f"- {h.get('at', '')[:10]} | {h.get('to_status', '')} ({h.get('actor', '')}): {h.get('note', '')}"
            for h in history
        ]
        hist_block = "\n".join(hist_lines) if hist_lines else "- કોઈ ઇતિહાસ નથી"
        return (
            "Draft for SWAGAT / CPGRAMS - not submitted\n\n"
            f"પ્રતિ,\nસક્ષમ અધિકારી ({case.get('department', 'General')} વિભાગ / {target})\n\n"
            f"વિષય: ફરિયાદ અરજી — કેસ નં. {case.get('id', '')}\n\n"
            "મહોદય,\n"
            f"હું {case.get('name', '')}, ગામ {case.get('village', '')}, વોર્ડ {case.get('ward', '')} નો/ની રહેવાસી છું. "
            "મારી નીચે મુજબની ફરિયાદ છે:\n"
            f"{case.get('problem', '')}\n\n"
            f"હાલની સ્થિતિ: {case.get('status', '')} | પ્રાથમિકતા: {case.get('priority', '')} | "
            f"એસ્કેલેશન સ્તર: {level} ({target})\n"
            f"રેટિંગ: {case.get('rating', '') or '-'}\n\n"
            "કેસ ઇતિહાસ:\n"
            f"{hist_block}\n\n"
            "કૃપા કરીને આ સમસ્યાનો વહેલી તકે નિકાલ કરવા વિનંતી છે.\n\n"
            f"આપનો/આપની વિશ્વાસુ,\n{case.get('name', '')}\n"
            f"ગામ: {case.get('village', '')}, વોર્ડ: {case.get('ward', '')}"
        )

    hist_lines = [
        f"- {h.get('at', '')[:10]} | {h.get('to_status', '')} ({h.get('actor', '')}): {h.get('note', '')}"
        for h in history
    ]
    hist_block = "\n".join(hist_lines) if hist_lines else "- No history recorded"
    return (
        "Draft for SWAGAT / CPGRAMS - not submitted\n\n"
        f"To,\nThe Concerned Officer ({case.get('department', 'General')} Department / {target})\n\n"
        f"Subject: Formal Grievance — Case ID {case.get('id', '')}\n\n"
        "Respected Sir/Madam,\n"
        f"I, {case.get('name', '')}, resident of village {case.get('village', '')}, Ward {case.get('ward', '')}, "
        "respectfully submit the following grievance:\n"
        f"{case.get('problem', '')}\n\n"
        f"Current Status: {case.get('status', '')} | Priority: {case.get('priority', '')} | "
        f"Escalation Level: {level} ({target})\n"
        f"Citizen Rating: {case.get('rating', '') or '-'}\n\n"
        "Case History:\n"
        f"{hist_block}\n\n"
        "I request you to kindly inspect and resolve this issue at the earliest.\n\n"
        f"Sincerely,\n{case.get('name', '')}\n"
        f"Village: {case.get('village', '')}, Ward: {case.get('ward', '')}"
    )
