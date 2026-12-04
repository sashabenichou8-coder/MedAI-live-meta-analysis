"""MedAI Live: combine first extraction, blinded second review (Pinel, Bichat) and adjudication (Trousseau)
into data/verification.json (final decisions + agreement statistics)."""
import json, os, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
# Adjudication rules decided by the review team (documented on the Methods page)
KEEP = {'42733550': 'AI-drafted after-visit summaries: in scope here (clinical documentation step)',
        '41482562': 'Mixed population (cancer and non-cancer angiography): kept, not cancer-only'}
FIRST_2X2 = {'41212562': 'AI-only arm (passive digital marker) vs usual care is the contrast that isolates the AI'}

def kappa(pairs):
    n = len(pairs); po = sum(a == b for a, b in pairs) / n
    ca, cb = collections.Counter(a for a, _ in pairs), collections.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return round((po - pe) / (1 - pe), 2) if pe < 1 else None

def main():
    first = {t['pmid']: t for t in json.load(open(P('data', 'trials_merged.json')))['trials'] if t['source'] == 'medai-search' or t['source'] == 'medai-crosscheck'}
    r2 = {}
    for f in ('review2_pinel_blinded.json', 'review2_bichat_blinded.json'):
        for c in json.load(open(P('docs', 'agents', f)))['coded']:
            r2[str(c['pmid'])] = c
    adj = {}
    if os.path.exists(P('docs', 'agents', 'adjudication_trousseau.json')):
        adj = {str(d['pmid']): d for d in json.load(open(P('docs', 'agents', 'adjudication_trousseau.json')))['decisions']}
    final, stats = {}, collections.Counter()
    for p, c in r2.items():
        t = first.get(p)
        if not t:
            continue
        f = {}
        if c['eligible'] is False and p not in KEEP:
            f = dict(eligible=False, exclusion_reason='Second review: ' + (c.get('exclusion_reason') or 'not eligible'))
        else:
            a = adj.get(p, {})
            s1, s2 = t['stage'], c.get('stage') or t['stage']
            d1, d2 = t.get('direction') or 'unclear', c.get('direction') or d1
            f['stage'] = s1 if s1 == s2 or p in KEEP else a.get('stage', s2)
            f['direction'] = d1 if d1 == d2 else a.get('direction', d2)
            b1, b2 = t.get('binary_primary'), c.get('binary_primary')
            if p in FIRST_2X2 or not b2:
                f['binary_primary'] = b1
            else:
                f['binary_primary'] = b2
            f['adjudicated'] = bool(a)
        final[p] = f
    elig = [p for p in r2 if p in first]
    both = [p for p in elig if r2[p]['eligible'] is not False]
    st = [(first[p]['stage'], r2[p]['stage']) for p in both]
    dr = [(first[p].get('direction') or 'unclear', r2[p]['direction']) for p in both]
    excl = sum(1 for p in elig if r2[p]['eligible'] is False and p not in KEEP)
    table = [dict(item='Eligibility (included by the search agent)', n=len(elig), agree=len(both), kappa=None),
             dict(item='Step of care', n=len(st), agree=sum(a == b for a, b in st), kappa=kappa(st)),
             dict(item='Direction of effect (primary outcome)', n=len(dr), agree=sum(a == b for a, b in dr), kappa=kappa(dr))]
    text = (f"Every one of the {len(elig)} trials included by the search agents was re-assessed from its abstract by a second agent (Pinel or Bichat) that did not see the first decisions. "
            f"The second reviewers confirmed eligibility for {len(both)} ({round(100*len(both)/len(elig))}%); after adjudication {excl} were excluded, mostly non-clinical populations (healthy volunteers, students or workers without a condition, vaccine promotion) and chatbots or controllers without machine learning. "
            f"Among trials kept by both, the step of care agreed in {table[1]['agree']}/{table[1]['n']} (κ = {table[1]['kappa']}) and the direction of effect in {table[2]['agree']}/{table[2]['n']} (κ = {table[2]['kappa']}); "
            f"{sum(1 for x in final.values() if x.get('adjudicated'))} disagreements were settled by a third agent (Trousseau) from the abstract, and 2 exclusions were overruled by the review team (AI-drafted after-visit summaries belong to the documentation step here; a mixed cancer and non-cancer population is not cancer-only).")
    json.dump(dict(final=final, reliability=dict(text=text, table=table), excluded_review=excl), open(P('data', 'verification.json'), 'w'), indent=1, ensure_ascii=False)
    print(text)

if __name__ == '__main__':
    main()
