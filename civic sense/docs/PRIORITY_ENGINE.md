# Priority Engine Specification — CivicPulse

## 1. Overview
The Priority Engine calculates a transparent, explainable priority score (`0–100`) for every civic complaint so municipal authorities address life-safety hazards, high-impact recurring issues, and sensitive locations first.

- **Implementation Status**: `IMPLEMENTED & VERIFIED (backend/app/services/priority_engine.py)`

---

## 2. Weighted Scoring Formula

$$\text{Priority Score} = (S \times w_s) + (F \times w_f) + (I \times w_i) + (A \times w_a) + (L \times w_l)$$

Where every input factor is normalized to `[0, 100]` and default weights sum to `1.00`:

| Factor | Symbol | Default Weight | Normalization Logic |
|---|---|---|---|
| **Issue Severity** | $S$ | `0.30` | Category baseline severity + keyword/context severity modifiers (e.g., "exposed wire", "burst main", "collapsed road") clamped to `[0, 100]`. **Independent of AI confidence.** |
| **Report Frequency** | $F$ | `0.20` | Derived from `report_count` (1 + confirmed duplicates + nearby active reports): `min(100, 20 + 20 * log2(report_count))` or stepped curve (`1 -> 20`, `2 -> 45`, `3 -> 65`, `5+ -> 90..100`). |
| **Safety Impact** | $I$ | `0.25` | Category safety baseline + hazard indicators (electrical danger, open manhole, deep floodwater, road blockage). Triggers `escalation_eligible = True` when `I >= 85`. |
| **Complaint Age** | $A$ | `0.10` | Linear/logarithmic aging based on hours elapsed since submission for unresolved complaints (e.g., `min(100, (hours_open / 168) * 100)` where 7 days = 100). |
| **Location Sensitivity** | $L$ | `0.15` | Based on `sensitivity_zone`: `hospital_zone = 95`, `school_zone = 90`, `major_arterial = 75`, `industrial = 60`, `standard = 40`. |

Weights and thresholds are stored in `priority_configs` and editable by Administrators (validated so weights sum to `1.00`).

---

## 3. Priority Thresholds & Escalation Rules

| Score Range | Priority Level | Color Code | Action Expectations |
|---|---|---|---|
| `80 – 100` | **Critical** | Red | Immediate officer alert + eligible for rapid escalation |
| `60 – 79` | **High** | Orange | Same-day triage & department dispatch |
| `40 – 59` | **Medium** | Yellow | Scheduled municipal queue |
| `0 – 39` | **Low** | Slate/Blue | Routine maintenance cycle |

### Mandatory Engineering Rules
1. **AI Confidence Independence**: `ai_confidence` is NEVER a factor in severity or priority. A complaint with `ai_confidence = 0.25` describing a burst water main near a hospital still scores Critical.
2. **Critical Safety Escalation**: If `safety_score >= 85` or critical hazard keywords are verified, `escalation_eligible = True` and a floor rule ensures the complaint is at least **High** (`>= 65`) even on initial single report (`age = 0`, `frequency = 1`).
3. **Explainability**: Every `PriorityAssessment` persists `explanation_json` containing each factor's raw input, normalized score, weight, weighted contribution, and human-readable rationale sentences.
4. **Manual Override & Auditability**: Municipal Officers and Admins may override a complaint's priority score/level ONLY by providing a non-empty `override_reason`. Overrides mark `is_priority_overridden = True`, create a new `PriorityAssessment` row (`is_manual_override = True`), and append an immutable record to `audit_logs`.

---

## 4. Example Calculation

**Scenario**: Burst water pipeline (`water_leakage`) outside a school (`school_zone`), reported by 3 citizens (`report_count = 3`), open for 24 hours:
- $S = 80$ (burst main) -> $80 \times 0.30 = 24.0$
- $F = 65$ (3 reports) -> $65 \times 0.20 = 13.0$
- $I = 75$ (flooding hazard & slippery road) -> $75 \times 0.25 = 18.75$
- $A = 14.3$ (24h / 168h * 100) -> $14.3 \times 0.10 = 1.43$
- $L = 90$ (`school_zone`) -> $90 \times 0.15 = 13.5$
- **Final Score**: `24.0 + 13.0 + 18.75 + 1.43 + 13.5 = 70.68` -> **High** (`60–79`).
