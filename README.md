# MedAI Live

Living systematic review and meta-analysis of randomized controlled trials of artificial intelligence across medicine, organised by the step of care where the AI acts: screening & early detection, triage & diagnosis, treatment decisions, procedures & surgery, monitoring & deterioration, patient-facing tools, clinical documentation.

Site: https://sashabenichou8-coder.github.io/MedAI-live-meta-analysis/ · Oncology arm: [OncoAI Live](https://sashabenichou8-coder.github.io/OncoAI-live-meta-analysis/)

Authors: Sasha Benichou, Jean-Emmanuel Bibault (Radiation Oncology Department, Georges Pompidou European Hospital, AP-HP, Paris).

**Status (4 December 2026): preliminary.** PubMed only, titles and abstracts, AI-agent screening and extraction with blinded second review and adjudication; no full text, no risk-of-bias assessment and no human verification yet.

## Pipeline

| Step | File |
|---|---|
| Shared protocol (eligibility, step-of-care definitions, extraction schema) | `docs/PROTOCOL.md` |
| Search and first extraction by 4 agents (specialty blocks) | `docs/agents/search_*.json` |
| Merge, de-duplication, exclusions, import of OncoAI Live trials | `data/trials_merged.json` |
| Blinded second review (Pinel, Bichat) and adjudication (Trousseau) | `docs/agents/review2_*`, `docs/agents/adjudication_trousseau.json` → `scripts/build_verification.py` → `data/verification.json` |
| Site data and meta-analysis input | `scripts/build_data.py` → `results/evidence_map.json`, `data/meta_input.csv` |
| Random-effects meta-analysis (REML, metafor) | `scripts/run_medai.R` → `results/forest_data.json` |

Rebuild:

```bash
python3 scripts/build_verification.py
python3 scripts/build_data.py
Rscript scripts/run_medai.R
```

## Site

Static GitHub Pages site (no build step): `index.html` (overview and care-pathway map; hover a step to see its specialties), `trials.html`, `meta-analysis.html`, `synthesis.html` (SWiM), `category.html` (one page per step of care), `methods.html`, `about.html`. A header switch filters every page: all of medicine, beyond oncology, cancer care.

Disclaimer: for scientific communication only; not medical advice.
