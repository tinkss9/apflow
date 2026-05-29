# APFlow Release Context

> **Purpose:** Live catalog for APFlow. Read before editing.
>
> **Last updated:** 2026-05-24

---

## 🚨 CRITICAL RULES

1. Never modify invoice extraction without tests.
2. Never break approval workflow state machine.
3. Always run `python scripts/guardian.py --mode commit` before committing.

---

## 📦 Recently Shipped

### 2026-05-24 — APFlow MVP
- **Status:** ✅ Foundation complete
- **Files:**
  - `backend/app/services/invoice_extraction.py` — AI extraction (GPT-4o + Textract)
  - `backend/app/services/approval_workflow.py` — No-code workflow builder
  - `backend/app/services/gl_coding.py` — Auto GL coding
  - `frontend/src/components/Upload.js` — Drag & drop PDF upload
- **Do NOT:** Remove extraction pipeline, break workflow states, delete audit logs

---

## 🔒 Forbidden Regressions

1. Removing AI extraction service
2. Breaking approval workflow state transitions
3. Removing GL coding engine
4. Modifying auth without tests

---

## 🧪 Pre-Release Checklist

- [ ] `python scripts/guardian.py --mode commit` passes
- [ ] `python scripts/guardian.py --mode merge` passes
- [ ] Backend tests pass
- [ ] Frontend builds

---

*Maintained by AI agents.*
