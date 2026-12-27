from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import db
import rules


def create_case(fields: Dict[str, str], original_text: str, lang: str = "en") -> Dict[str, Any]:
    cid = db.next_case_id()
    masked_orig = rules.mask_sensitive(original_text)
    dept = fields.get("department", "General")
    if dept not in rules.VALID_DEPARTMENTS:
        dept = "General"
    case = db.create_case_row(
        {
            "id": cid,
            "name": rules.mask_sensitive(fields.get("name", "")),
            "village": rules.mask_sensitive(fields.get("village", "")),
            "ward": rules.normalize_ward(fields.get("ward", "")),
            "problem": rules.mask_sensitive(fields.get("problem", "") or masked_orig),
            "problem_original": masked_orig,
            "department": dept,
            "priority": fields.get("priority", "Normal") if fields.get("priority") in ("Normal", "High") else "Normal",
            "status": "New",
            "deadline": "",
            "escalation_level": 0,
            "last_escalated_deadline": "",
            "lang": "gu" if lang == "gu" else "en",
            "rating": "",
            "created_at": db.now_iso(),
        }
    )
    db.add_history(cid, "", "New", "agent", "Case draft created")
    db.add_agent_log(cid, "create_case", f"Created draft {cid} in department {dept}")
    return case


def ask_details(case_id: str, lang: str = "en") -> Tuple[Dict[str, Any], Optional[str]]:
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case {case_id} not found")
    missing = rules.missing_fields(case)
    if missing:
        field = missing[0]
        if case["status"] != "Details Needed":
            prev = case["status"]
            case = db.update_case(case_id, {"status": "Details Needed"})  # type: ignore
            db.add_history(case_id, prev, "Details Needed", "agent", f"Missing {field}")
        q = rules.missing_field_question(field, lang)
        field_label = {"name": "name", "village": "village", "ward": "ward", "problem": "problem description"}.get(field, field)
        db.add_agent_log(case_id, "ask_details", f"Asked for the {field_label} because it was missing")
        return case, q
    else:
        if case["status"] in ("New", "Details Needed"):
            prev = case["status"]
            case = db.update_case(case_id, {"status": "Ready to Submit"})  # type: ignore
            db.add_history(case_id, prev, "Ready to Submit", "agent", "All required fields collected")
            db.add_agent_log(case_id, "ask_details", "All required fields present; moved to Ready to Submit")
        return case, None


def apply_followup_answer(
    case_id: str, answer_text: str, extracted: Dict[str, str], lang: str = "en"
) -> Tuple[Dict[str, Any], Optional[str]]:
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case {case_id} not found")
    masked = rules.mask_sensitive(answer_text).strip()
    missing_before = rules.missing_fields(case)

    updates: Dict[str, Any] = {}
    for f in ("name", "village", "ward"):
        if not str(case.get(f, "")).strip() and str(extracted.get(f, "")).strip():
            updates[f] = rules.normalize_ward(extracted[f]) if f == "ward" else extracted[f]

    # If the user answered with a plain value for the first missing field
    if missing_before:
        first_missing = missing_before[0]
        if first_missing not in updates and masked:
            if first_missing == "ward":
                updates["ward"] = rules.normalize_ward(masked)
            else:
                updates[first_missing] = masked

    if updates:
        case = db.update_case(case_id, updates)  # type: ignore

    return ask_details(case_id, lang)


def submit_case(case_id: str, confirm: bool = False, edits: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case {case_id} not found")
    if not confirm:
        db.add_agent_log(case_id, "submit_case", "Refused submission: villager confirmation required")
        raise PermissionError("Cannot submit without villager confirmation")

    if edits:
        clean_edits: Dict[str, Any] = {}
        for k in ("name", "village", "problem"):
            if k in edits and edits[k] is not None:
                clean_edits[k] = rules.mask_sensitive(str(edits[k])).strip()
        if "ward" in edits and edits["ward"] is not None:
            clean_edits["ward"] = rules.normalize_ward(str(edits["ward"]))
        if "department" in edits and edits["department"] in rules.VALID_DEPARTMENTS:
            if edits["department"] != case["department"]:
                db.add_agent_log(
                    case_id,
                    "change_department",
                    f"Department changed from {case['department']} to {edits['department']} during confirm",
                )
            clean_edits["department"] = edits["department"]
        case = db.update_case(case_id, clean_edits)  # type: ignore

    missing = rules.missing_fields(case)
    if missing:
        raise ValueError(f"Cannot submit; missing required fields: {', '.join(missing)}")

    oo_scope = rules.is_court_or_rti(case.get("problem", ""))
    if oo_scope:
        msg = rules.out_of_scope_message(oo_scope, case.get("lang", "en"))
        db.add_agent_log(case_id, "submit_case", f"Blocked out-of-scope ({oo_scope}): needs different channel")
        raise ValueError(msg)

    if case["status"] not in ("Ready to Submit", "New", "Details Needed"):
        raise ValueError(f"Case {case_id} is already in status {case['status']}")

    prev = case["status"]
    deadline = rules.compute_deadline(case["department"], db.now())
    case = db.update_case(
        case_id,
        {"status": "Submitted", "deadline": deadline},
    )  # type: ignore
    db.add_history(case_id, prev, "Submitted", "villager", "Confirmed and submitted")
    db.add_agent_log(
        case_id,
        "submit_case",
        f"Submitted case to {case['department']} with deadline {rules.format_ist(deadline)}",
    )
    return case


def send_reminder(case_id: str, reason: str) -> None:
    case = db.get_case(case_id)
    if not case:
        return
    db.add_history(
        case_id,
        case["status"],
        case["status"],
        "agent",
        f"Reminder sent to {case['department']}: {reason}",
    )
    db.add_agent_log(case_id, "send_reminder", reason)


def escalate(case_id: str) -> Dict[str, Any]:
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case {case_id} not found")
    old_deadline = case["deadline"]
    if case.get("last_escalated_deadline") == old_deadline and old_deadline:
        return case

    current_level = int(case.get("escalation_level", 0) or 0)
    if current_level >= 2:
        return case

    prev = case["status"]
    new_level = current_level + 1
    target = rules.escalation_target(new_level)
    new_deadline = rules.compute_deadline(case["department"], db.now())
    case = db.update_case(
        case_id,
        {
            "status": "Escalated",
            "escalation_level": new_level,
            "deadline": new_deadline,
            "last_escalated_deadline": old_deadline,
        },
    )  # type: ignore
    db.add_history(
        case_id,
        prev,
        "Escalated",
        "agent",
        f"Deadline {old_deadline} passed; escalated to level {new_level} ({target})",
    )
    db.add_agent_log(
        case_id,
        "escalate",
        f"Deadline passed while {prev}, so escalated to {target} (Level {new_level})",
    )
    send_reminder(case_id, f"Escalation level {new_level} ({target}) notice")
    return case


def check_status(case_id: str) -> Dict[str, Any]:
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case {case_id} not found")
    if (
        case["status"] in ("Submitted", "In Progress", "Escalated")
        and int(case.get("escalation_level", 0) or 0) < 2
        and case.get("deadline")
    ):
        try:
            dl = datetime.fromisoformat(case["deadline"])
            if db.now() > dl and case.get("last_escalated_deadline") != case["deadline"]:
                return escalate(case_id)
        except ValueError:
            pass
    return case


def check_all_cases() -> List[Dict[str, Any]]:
    cases = db.list_cases()
    updated = []
    for c in cases:
        updated.append(check_status(c["id"]))
    return updated


def officer_accept(case_id: str) -> Dict[str, Any]:
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case {case_id} not found")
    if case["status"] not in ("Submitted", "Escalated"):
        raise ValueError(f"Officer cannot accept case in status {case['status']}")
    prev = case["status"]
    case = db.update_case(case_id, {"status": "In Progress"})  # type: ignore
    db.add_history(case_id, prev, "In Progress", "officer", "Accepted by officer")
    db.add_agent_log(case_id, "officer_accept", f"Officer accepted case from {prev}")
    return case


def officer_resolve(case_id: str) -> Dict[str, Any]:
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case {case_id} not found")
    if case["status"] not in ("Submitted", "In Progress", "Escalated"):
        raise ValueError(f"Officer cannot resolve case in status {case['status']}")
    prev = case["status"]
    case = db.update_case(case_id, {"status": "Resolved"})  # type: ignore
    db.add_history(case_id, prev, "Resolved", "officer", "Marked resolved by officer")
    db.add_agent_log(case_id, "officer_resolve", f"Officer resolved case from {prev}")
    return case


def close_case(case_id: str, rating: str = "") -> Dict[str, Any]:
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case {case_id} not found")
    if case["status"] != "Resolved":
        raise ValueError(f"Can only close a Resolved case, got {case['status']}")
    clean_rating = rating if rating in rules.VALID_RATINGS else ""
    updates: Dict[str, Any] = {"status": "Closed"}
    if clean_rating:
        updates["rating"] = clean_rating
    case = db.update_case(case_id, updates)  # type: ignore
    note = f"Confirmed fixed (rating: {clean_rating})" if clean_rating else "Confirmed fixed"
    db.add_history(case_id, "Resolved", "Closed", "villager", note)
    db.add_agent_log(case_id, "close_case", f"Villager confirmed problem is fixed{f' (rating: {clean_rating})' if clean_rating else ''}")
    return case


def reopen(case_id: str, rating: str = "") -> Dict[str, Any]:
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case {case_id} not found")
    if case["status"] != "Resolved":
        raise ValueError(f"Can only reopen a Resolved case, got {case['status']}")
    clean_rating = rating if rating in rules.VALID_RATINGS else ""
    current_level = int(case.get("escalation_level", 0) or 0)
    new_level = min(2, current_level + 1)
    target = rules.escalation_target(new_level)
    new_deadline = rules.compute_deadline(case["department"], db.now())
    updates: Dict[str, Any] = {
        "status": "In Progress",
        "priority": "High",
        "escalation_level": new_level,
        "deadline": new_deadline,
    }
    if clean_rating:
        updates["rating"] = clean_rating
    case = db.update_case(case_id, updates)  # type: ignore
    reason_lbl = f"Poor rating" if clean_rating == "Poor" else "not fixed"
    db.add_history(
        case_id,
        "Resolved",
        "In Progress",
        "villager",
        f"Reopened ({reason_lbl}): escalated to level {new_level} ({target}), priority High",
    )
    db.add_agent_log(
        case_id,
        "reopen",
        f"Villager reported {reason_lbl}; reopened one level higher to level {new_level} ({target}) with High priority and deadline {new_deadline}",
    )
    return case


def change_department(case_id: str, new_department: str, actor: str = "user") -> Dict[str, Any]:
    if new_department not in rules.VALID_DEPARTMENTS:
        raise ValueError(f"Invalid department: {new_department}")
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case {case_id} not found")
    old_dept = case["department"]
    if old_dept == new_department:
        return case
    updates: Dict[str, Any] = {"department": new_department}
    note = f"Department changed from {old_dept} to {new_department}"
    if case["status"] in ("Submitted", "In Progress", "Escalated"):
        # Recalculate deadline from original submission time using the new department's rule
        hist = db.get_history(case_id)
        base_dt = db.now()
        for h in hist:
            if h.get("to_status") == "Submitted" and h.get("at"):
                try:
                    base_dt = datetime.fromisoformat(h["at"])
                    break
                except ValueError:
                    pass
        new_dl = rules.compute_deadline(new_department, base_dt)
        updates["deadline"] = new_dl
        note += f"; deadline recalculated to {rules.format_ist(new_dl)}"
    case = db.update_case(case_id, updates)  # type: ignore
    # Record department change as its own history event, not a second "Submitted"
    db.add_history(
        case_id,
        case["status"],
        "Department Changed",
        actor,
        note,
    )
    db.add_agent_log(
        case_id,
        "change_department",
        f"{actor} changed department from {old_dept} to {new_department}"
        + (f" and recalculated deadline from submission time" if "deadline" in updates else ""),
    )
    return case


def next_action_label(case: Dict[str, Any]) -> str:
    st = case.get("status", "")
    if st in ("New", "Details Needed"):
        return "Answer follow-up question"
    if st == "Ready to Submit":
        return "Review & Confirm submission"
    if st == "Submitted":
        return "Waiting for officer to accept"
    if st == "In Progress":
        return "Officer working on issue"
    if st == "Escalated":
        lvl = int(case.get("escalation_level", 1) or 1)
        return f"Escalated (Level {lvl} — {rules.escalation_target(lvl)}) — awaiting officer"
    if st == "Resolved":
        return "Confirm Fixed or Not fixed"
    if st == "Closed":
        return "Case closed"
    return ""
