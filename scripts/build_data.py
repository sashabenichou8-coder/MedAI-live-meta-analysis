"""MedAI Live: build the site data (results/*.json) from the merged extraction.

Inputs  data/trials_merged.json       merged, de-duplicated extraction (4 search agents + OncoAI Live)
        data/oncoai_det_studies.json  study-level detection RRs from OncoAI Live (same extraction)
        data/verification.json        blinded second-review decisions (optional, applied when present)
Outputs results/evidence_map.json, data/meta_input.csv (read by scripts/run_medai.R)
"""
import csv, json, math, collections, datetime, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
SNAP = '2026-12-04'

STAGES = {  # key -> site domain label used everywhere
    'screening': 'screening and early detection',
    'diagnosis': 'triage and diagnosis',
    'treatment': 'treatment decisions',
    'procedures': 'procedures and surgery',
    'monitoring': 'monitoring and deterioration',
    'patient': 'patient-facing tools',
    'documentation': 'clinical documentation',
}
AITYPE = {'CADe/CADx': 'Computer-aided detection / diagnosis', 'ML prediction': 'Prediction models (ML)', 'DL imaging': 'Deep learning on images or signals',
          'NLP/LLM': 'Language models / NLP', 'chatbot': 'Chatbots & conversational agents', 'RL/closed-loop': 'Reinforcement learning / adaptive control',
          'other': 'Other AI', 'Ambient AI scribe': 'Ambient AI scribes'}

def spec_group(s, onc):
    s = (s or '').strip()
    if onc and s == 'Oncology':
        return 'Oncology'
    first = s.split('/')[0].strip()
    m = {
        'Anaesthesiology': 'Anaesthesiology', 'Obstetric anaesthesia': 'Anaesthesiology', 'Anaesthesia': 'Anaesthesiology',
        'Lifestyle': 'Prevention & public health', 'Public health': 'Prevention & public health',
        'Rehabilitation': 'Musculoskeletal, rehabilitation & pain', 'Orthopaedic surgery': 'Musculoskeletal, rehabilitation & pain',
        'Hand surgery': 'Musculoskeletal, rehabilitation & pain', 'Pain medicine': 'Musculoskeletal, rehabilitation & pain',
        'Ophthalmic surgery': 'Ophthalmology', 'Radiology (non-cancer)': 'Radiology', 'Hospital medicine': 'Internal & hospital medicine',
        'Internal medicine': 'Internal & hospital medicine', 'General patient chatbot': 'Multispecialty', 'Multispecialty outpatient': 'Multispecialty',
        'Primary care': 'Primary care', 'Family medicine': 'Primary care', 'Paediatrics': 'Paediatrics', 'Obstetrics': 'Obstetrics & fertility',
        'Fertility': 'Obstetrics & fertility', 'Gynaecology': 'Obstetrics & fertility', 'Critical care': 'Critical & emergency care',
        'Emergency medicine': 'Critical & emergency care', 'Respiratory': 'Respiratory medicine', 'Pulmonology': 'Respiratory medicine',
        'Infectious diseases': 'Infectious diseases', 'Hepatology': 'Gastroenterology & hepatology', 'Gastroenterology': 'Gastroenterology & hepatology',
        'Endocrinology': 'Endocrinology & diabetes', 'Diabetology': 'Endocrinology & diabetes', 'Psychiatry': 'Psychiatry & mental health',
        'Mental health': 'Psychiatry & mental health', 'Psychology': 'Psychiatry & mental health', 'Interventional surgery': 'Surgery', 'General surgery': 'Surgery', 'Cardiac surgery': 'Surgery', 'Plastic surgery': 'Surgery',
        'Orthopaedics': 'Musculoskeletal, rehabilitation & pain', 'Musculoskeletal': 'Musculoskeletal, rehabilitation & pain',
        'Dermatology (non-cancer)': 'Dermatology', 'Interventional radiology': 'Radiology',
    }
    for k, v in m.items():
        if first.lower() == k.lower():
            return v
    return first or 'Not specified'

def ai_theme(t):
    if t.get('ai_type'):
        return AITYPE.get(t['ai_type'], 'Other AI')
    th = (t.get('oncoai_theme') or '') + ' ' + (t.get('oncoai_domain') or '')
    for k, v in (('olonoscopy', 'Computer-aided detection / diagnosis'), ('ndoscopy', 'Computer-aided detection / diagnosis'),
                 ('Patient-facing', 'Chatbots & conversational agents'), ('Risk prediction', 'Prediction models (ML)'),
                 ('Imaging', 'Deep learning on images or signals'), ('biopsy', 'Deep learning on images or signals'), ('Radiotherapy', 'Deep learning on images or signals')):
        if k in th:
            return v
    return 'Other AI'

def prisma(n_src, excluded, n_final):
    import glob
    ids, q, hits = collections.defaultdict(set), 0, 0
    for f in sorted(glob.glob(P('docs', 'agents', 'search_*.json'))):
        d = json.load(open(f)); q += len(d['queries']); hits += sum(x['n'] for x in d['queries'] if isinstance(x.get('n'), int))
        for k in ('included', 'excluded', 'out_of_scope'):
            ids[k] |= {str(t['pmid']) for t in d[k]}
    allids = set().union(*ids.values())
    return dict(queries=q, hits=hits, assessed=len(allids), screened_out=len(allids - ids['included'] - ids['out_of_scope']),
                out_of_scope=len(ids['out_of_scope'] - ids['included']), included_search=len(ids['included']),
                excluded_after=dict(collections.Counter(v for k, v in excluded.items() if k in ids['included'] and not v.startswith('Second review'))),
                imported=dict(oncoai=n_src.get('oncoai', 0), scribes=n_src.get('oncoai-scribes', 0), crosscheck=n_src.get('medai-crosscheck', 0)),
                included=n_final)

def main():
    src = json.load(open(P('data', 'trials_merged.json')))
    ver = json.load(open(P('data', 'verification.json'))) if os.path.exists(P('data', 'verification.json')) else None
    final = ver.get('final', {}) if ver else {}
    det = json.load(open(P('data', 'oncoai_det_studies.json')))
    detdir = {}
    for s in det:
        p = s['id'].replace('PMID', '').rstrip('ab')
        detdir[p] = 'ai' if s['lo'] > 1 else ('harm' if s['hi'] < 1 else 'none')
    trials, excluded = [], dict(src['excluded'])
    for t in src['trials']:
        p = str(t['pmid'])
        f = final.get(p, {})
        if f.get('eligible') is False:
            excluded[p] = f.get('exclusion_reason') or 'Excluded at second review'
            continue
        stage = f.get('stage') or t['stage']
        direction = f.get('direction') or t.get('direction') or detdir.get(p)
        bp = f['binary_primary'] if 'binary_primary' in f else t.get('binary_primary')
        onc = bool(t.get('oncology'))
        if t['source'] == 'oncoai' and 'colonoscopy' in (t.get('oncoai_domain') or ''):
            spec = 'Gastroenterology & hepatology'
        else:
            spec = spec_group(t.get('specialty'), onc)
        trials.append(dict(
            pmid=p, year=int(t['year']) if str(t.get('year') or '').isdigit() else None, title=t.get('title'), author=t.get('first_author') or '', journal=t.get('journal') or '',
            domain=STAGES[stage], stage=stage, theme=ai_theme(t),
            organ=spec, condition=t.get('condition'), oncology=onc, comparison=t.get('comparison'), design=t.get('design'),
            n=t.get('n'), n_unit=t.get('n_unit'), country=t.get('country'), primary_endpoint=t.get('primary_endpoint'),
            main_result=t.get('main_result'), swim=direction if direction in ('ai', 'none', 'mixed', 'unclear', 'harm') else 'unclear',
            preprint=bool(t.get('preprint')), source=t['source'], in_meta=False, double_reviewed=p in final or t['source'] != 'medai-search',
            binary_primary=bp))
    # ---- meta-analysis input -------------------------------------------------
    DETECT = {'33958795', '40484925', '39223284', '42998297', '40842182', '38916510', '41408416', '41212562'}
    SMOK = {'32149716', '35759328', '36633844', '40810943', '41557345'}
    rows = []
    byp = {t['pmid']: t for t in trials}
    for s in det:
        p = s['id'].replace('PMID', '').rstrip('ab')
        if p not in byp:
            continue
        t = byp[p]; t['in_meta'] = True
        rows.append(dict(ep='DET', comparison=s['comparison'], id=s['id'], label=s['label'], domain=t['domain'], population='Cancer or precancer',
                         yi=math.log(s['est']), vi=((math.log(s['hi']) - math.log(s['lo'])) / 3.92) ** 2, n=s.get('n') or ''))
    for t in trials:
        bp = t.get('binary_primary')
        ep = 'DET' if t['pmid'] in DETECT else 'SMOK' if t['pmid'] in SMOK else None
        if not ep or not bp or not all(bp.get(k) for k in ('n_ai', 'n_ctl')) or bp.get('events_ai') is None or bp.get('events_ctl') is None:
            continue
        a, n1, c, n2 = bp['events_ai'], bp['n_ai'], bp['events_ctl'], bp['n_ctl']
        if min(a, c, n1 - a, n2 - c) == 0:
            a, c, n1, n2 = a + .5, c + .5, n1 + 1, n2 + 1
        t['in_meta'] = True
        lab = f"{(t['author'] or '').split(' ')[0]} {t['year']}"
        rows.append(dict(ep=ep, comparison='replace' if t.get('comparison') == 'replace' else 'assist', id='PMID' + t['pmid'], label=lab, domain=t['domain'],
                         population='Cancer or precancer' if t['oncology'] else 'Other conditions',
                         yi=math.log((a / n1) / (c / n2)), vi=1 / a - 1 / n1 + 1 / c - 1 / n2, n=bp['n_ai'] + bp['n_ctl']))
    with open(P('data', 'meta_input.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    # ---- evidence map --------------------------------------------------------
    for t in trials:
        t.pop('binary_primary', None)
    trials.sort(key=lambda t: (-(t['year'] or 0), t['title'] or ''))
    n_src = collections.Counter(t['source'] for t in trials)
    em = dict(snapshot_date=SNAP,
              stage=f"Preliminary map ({SNAP}): {len(trials)} randomized trials from PubMed (2010 to December 2026), screened and extracted by AI agents with blinded second review; meta-analyses where a common binary outcome allows it.",
              prisma=prisma(n_src, excluded, len(trials)), reliability=ver.get('reliability') if ver else None, excluded_review=ver.get('excluded_review') if ver else None,
              trials=trials, excluded=[dict(pmid=k, reason=v) for k, v in sorted(excluded.items())])
    json.dump(em, open(P('results', 'evidence_map.json'), 'w'), ensure_ascii=False, indent=0)
    open(P('results', 'evidence_map.json'), 'a').write('\n')
    print(len(trials), 'trials', collections.Counter(t['stage'] for t in trials), len(rows), 'meta rows')

if __name__ == '__main__':
    main()
