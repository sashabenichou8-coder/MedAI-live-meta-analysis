# MedAI Live — search & extraction protocol (shared by all agents)

Goal: find EVERY randomized controlled trial of an AI tool used in real clinical care, in YOUR specialty block, published in English from 1 Jan 2010 to 1 Dec 2026 (PubMed).

ELIGIBLE
- Design: randomized (individual, cluster, crossover, stepped-wedge, factorial). Main report with results. Preprints indexed in PubMed: include, flag preprint=true.
- Intervention: an AI tool = machine learning, deep learning, computer-aided detection/diagnosis (CADe/CADx), NLP, large language model / chatbot, reinforcement learning, AI-based prediction model used prospectively. 
- Setting: real patients or clinicians in real care (or real patients using a patient-facing AI tool).
- Comparator: same care without the AI tool (or a non-AI version). Head-to-head AI vs AI: include and flag h2h=true.
EXCLUDE
- Non-randomized, pre-post, observational, protocols without results, reviews, conference abstracts, secondary analyses of an included trial (keep the main report), simulation / vignette / retrospective reader studies on archived images, education-only trials on students, purely rule-based CDS without ML, non-AI telemonitoring, robotic surgery without AI decision-making.
- OUT OF SCOPE for you (already covered by OncoAI Live): any trial in a cancer or precancerous-lesion population (incl. colonoscopy adenoma detection), and AI scribes / AI-drafted clinical documentation. Do NOT extract these; list their PMIDs in "out_of_scope" with a 3-word reason.

TOOLS: ToolSearch "select:mcp__PubMed__search_articles,mcp__PubMed__get_article_metadata,mcp__PubMed__find_related_articles". Quirk: if you set date_from you MUST also set date_to (use 3000/12/31). Combine AI terms ("artificial intelligence"[MeSH] OR "machine learning"[MeSH] OR "deep learning" OR "machine learning" OR "computer-aided" OR "neural network" OR "large language model" OR chatbot OR ChatGPT OR "natural language processing" OR algorithm-guided ...) with your specialty terms and with randomized designs (randomized controlled trial[pt] OR random*[tiab] OR "cluster randomized" OR "stepped wedge" OR crossover). Avoid bare "AI" alone. Run ≥ 15 queries, also find_related_articles on key trials, and harvest the RCTs listed in recent systematic reviews of AI RCTs in your specialties (read their abstracts / PMC full text). Fetch metadata (abstract) for every candidate before deciding.

CARE-STAGE CATEGORY (pick one, the stage where the AI acts):
- screening: screening & early detection in asymptomatic or at-risk people (e.g., diabetic retinopathy screening, AF / low-EF detection from ECG, osteoporosis screening)
- diagnosis: triage & diagnosis in symptomatic patients (ED triage, imaging diagnosis, fracture detection, infection diagnosis)
- treatment: treatment decisions & therapy (decision support for drugs/dosing, insulin dosing, closed-loop, antibiotic stewardship, ventilation/fluids, rehabilitation dosing)
- procedures: procedures & surgery (intra-procedural guidance, endoscopy quality not cancer detection, anaesthesia/BIS closed-loop, IVF embryo selection)
- monitoring: monitoring & deterioration (early-warning scores, sepsis alerts, ICU/ward prediction, remote monitoring with ML, hypotension prediction)
- patient: patient-facing tools & self-management (chatbots, apps, digital therapeutics with ML, adherence, mental-health conversational agents, education for patients)

EXTRACT per included trial (from abstract; PMC full text via mcp__PubMed__get_full_text_article only if needed for counts):
{ pmid, year, first_author, journal, title, specialty (e.g. Cardiology), condition (short, e.g. "Atrial fibrillation"), stage (one key above), ai_type (CADe/CADx | ML prediction | DL imaging | NLP/LLM | chatbot | RL/closed-loop | other), comparison ("assist" AI added to care | "replace" AI replaces a human step | "h2h"), design (parallel|cluster|crossover|stepped-wedge|factorial), n (randomized participants; if clinicians/clusters randomized say so in n_unit), n_unit ("patients"|"clinicians"|"clusters"|"encounters"), country, primary_endpoint, main_result (one sentence WITH numbers), direction ("ai" significant benefit on primary | "none" no significant difference/equivalence | "mixed" | "unclear" | "harm" significantly worse), binary_primary: {events_ai, n_ai, events_ctl, n_ctl, outcome, higher_is_better} or null (ONLY if the primary outcome is binary AND counts or exact % with arm sizes are in the abstract), preprint, notes }

OUTPUT: write JSON {"agent": NAME, "block": BLOCK, "queries":[{q, n}], "included":[...], "excluded":[{pmid, reason}], "out_of_scope":[{pmid, reason}]} to the path you are given. Never invent numbers: null if unreported. Final reply under 120 words: counts + anything surprising.
