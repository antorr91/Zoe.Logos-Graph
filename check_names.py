#!/usr/bin/env python3
"""
check_names.py - Zoe.Logos-Graph

Checks the scientific name of every species against the GBIF Backbone Taxonomy.

  misspelt?   GBIF knows the name only with another spelling
  outdated    GBIF lists the name as a synonym of another accepted name
  doubtful    GBIF marks the name as doubtful
  not found   GBIF does not know the name

Writes reports/names_check.csv and prints, for every problem, the command that renames
the species. Nothing is changed: you decide, following the reference list of each group
(METHODS.md, section 2). Domestic forms (Gallus gallus domesticus, Canis lupus
familiaris...) are listed too, but they are usually kept on purpose. A name kept on
purpose against GBIF goes in data/names_kept.csv (species, gbif_name, reason): it is
then listed with its reason, without a command, as long as GBIF proposes the same name.

  python check_names.py
"""
import csv, time
from urllib.parse import urlencode
import atlas

GBIF = 'https://api.gbif.org/v1/species/'


def check(sci):
    m = atlas.get_json(GBIF + 'match?' + urlencode({'name': sci, 'kingdom': 'Animalia', 'strict': 'false'}))
    if m is None:
        return 'no answer', '', ''
    kind, status = m.get('matchType') or 'NONE', m.get('status') or ''
    name = m.get('canonicalName') or ''
    if kind in ('NONE', 'HIGHERRANK'):
        return 'not found', name, ''
    accepted = name
    if status in ('SYNONYM', 'HOMOTYPIC_SYNONYM', 'HETEROTYPIC_SYNONYM', 'PROPARTE_SYNONYM', 'MISAPPLIED') \
            and m.get('acceptedUsageKey'):
        a = atlas.get_json(GBIF + str(m['acceptedUsageKey'])) or {}
        accepted = a.get('canonicalName') or m.get('species') or name
        return 'outdated', name, accepted
    if status == 'DOUBTFUL':
        return 'doubtful', name, accepted
    if kind == 'FUZZY' and name.lower() != sci.lower():
        return 'misspelt?', name, accepted
    return 'ok', name, accepted


def main():
    _, species, _, _ = atlas.load_species()
    atlas_names = {s['sci'] for s in species}
    kept_file = atlas.PROJ / 'data' / 'names_kept.csv'
    kept_names = {}
    if kept_file.exists():
        with open(kept_file, encoding='utf-8-sig', newline='') as f:
            kept_names = {r['species'].strip(): r for r in csv.DictReader(f) if (r.get('species') or '').strip()}
    rows, problems = [], []
    for i, s in enumerate(species, 1):
        verdict, gbif_name, accepted = check(s['sci'])
        domestic = len(s['sci'].split()) == 3
        if not domestic and len(accepted.split()) == 3:          # Carlito syrichta syrichta -> Carlito syrichta
            accepted = ' '.join(accepted.split()[:2])
        k = kept_names.get(s['sci'])
        kept = bool(k) and verdict not in ('ok', 'no answer') and \
            (k.get('gbif_name') or '').strip().lower() in (accepted.lower(), gbif_name.lower())
        rows.append({'species': s['sci'], 'english': s.get('en') or '', 'class': s.get('class_') or '',
                     'check': verdict, 'gbif_name': gbif_name, 'accepted_name': accepted,
                     'note': 'domestic form or subspecies, usually kept' if domestic and verdict != 'ok'
                     else 'kept: ' + (k.get('reason') or '').strip() if kept else ''})
        if verdict not in ('ok', 'no answer') and accepted and accepted != s['sci'] and not domestic and not kept:
            problems.append((verdict, s['sci'], accepted, accepted in atlas_names))
        if i % 100 == 0:
            print('  %d/%d' % (i, len(species)))
        time.sleep(0.1)
    atlas.REPORTS.mkdir(exist_ok=True)
    out = atlas.REPORTS / 'names_check.csv'
    with open(out, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r['check'] == 'ok', r['check'], r['species'])))
    count = {}
    for r in rows:
        count[r['check']] = count.get(r['check'], 0) + 1
    print('names: ' + ', '.join('%s %d' % kv for kv in sorted(count.items())) + '  -> %s' % out.relative_to(atlas.PROJ))
    kept_now = [r['species'] for r in rows if r['note'].startswith('kept: ')]
    if kept_now:
        print('kept on purpose (data/names_kept.csv): ' + ', '.join(kept_now))
    if problems:
        print('\nto rename a species (check the name first):')
        for verdict, old, new, exists in problems:
            if exists:
                print('  %-10s "%s" may be the same species as "%s", already in the atlas: check by hand'
                      % (verdict, old, new))
            else:
                print('  %-10s python rename_species.py "%s" "%s"' % (verdict, old, new))


if __name__ == '__main__':
    main()
