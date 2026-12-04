#!/usr/bin/env python3
"""
check_species.py - Zoe.Logos-Graph

Checks every species of the atlas against the inclusion rule (see METHODS.md):

  a species belongs in the atlas if
    A. at least 5 journal articles on its communication can be found in the open
       literature (OpenAlex or Europe PMC), or
    B. it has at least 5 good recordings (Xeno-Canto A/B, iNaturalist research grade,
       sound archives in GBIF). These species are shown as 'recordings only'.

For each species it counts
  - the papers shown on its page (confident and to check, the doubtful ones are not shown);
  - only when the page has fewer than 5: the communication papers OpenAlex finds for all
    its names (scientific name, older names, other spellings, English names), the count
    seed_species.py uses before adding a species. It is a loose count, an upper bound;
  - its recordings.

The OpenAlex counts are kept in data/species_check.json with the names searched, so a run
stopped by the daily budget goes on where it stopped, and a species is counted again
when its names change.

  python check_species.py            writes reports/species_check.csv and a summary
  python check_species.py --offline  page counts only, no OpenAlex

Nothing is removed from the atlas: the report says which species meet neither rule,
and the decision stays with you.
"""
import csv, argparse
import atlas

ap = argparse.ArgumentParser()
ap.add_argument('--offline', action='store_true')
ap.add_argument('--min', type=int, default=5, help='papers needed (rule A)')
ap.add_argument('--min-recordings', type=int, default=5, help='recordings needed (rule B)')
args = ap.parse_args()

CACHE = atlas.PROJ / 'data' / 'species_check.json'
OUT = atlas.REPORTS / 'species_check.csv'


def main():
    html, species, eq, end = atlas.load_species()
    syn = atlas.read_json(atlas.SYNONYMS, {})
    cache = atlas.read_json(CACHE, {})
    names_of = lambda s: '|'.join(atlas.search_names(s, syn, True))

    added = set()                                     # the species added in November 2026
    new_csv = atlas.PROJ / 'new_species.csv'
    if new_csv.exists():
        with open(new_csv, encoding='utf-8-sig', newline='') as f:
            added = {r['sci'].strip() for r in csv.DictReader(f)}

    page = {s['sci']: len(s.get('papers') or []) for s in species}
    sure = {s['sci']: sum(1 for p in s.get('papers') or [] if not p.get('check')) for s in species}
    recs = {s['sci']: len(s.get('recordings') or []) for s in species}

    todo = [s for s in species if page[s['sci']] < args.min
            and (cache.get(s['sci']) or {}).get('names') != names_of(s)]
    if todo and not args.offline:
        print('OpenAlex: counting communication papers for %d species' % len(todo))
        try:
            for i, s in enumerate(todo, 1):
                n = atlas.count_comm_papers(s, syn)
                if n is not None:
                    cache[s['sci']] = {'openalex': n, 'date': atlas.today(), 'names': names_of(s)}
                if i % 50 == 0:
                    atlas.write_json(CACHE, cache)
                    print('  %d/%d' % (i, len(todo)))
        except atlas.OpenAlexLimit:
            print('OpenAlex daily budget used up: run again after 01:00 Italian time to finish')
        atlas.write_json(CACHE, cache)

    rows = []
    for s in species:
        sci = s['sci']
        oa = (cache.get(sci) or {}).get('openalex')
        if page[sci] >= args.min or (oa or 0) >= args.min:
            rule = 'A papers'
        elif recs[sci] >= args.min_recordings:
            rule = 'B recordings only' if page[sci] == 0 else 'B recordings (few papers)'
        elif oa is None:
            rule = 'not checked yet'
        else:
            rule = 'neither'
        rows.append({'sci': sci, 'en': s.get('en') or '', 'class': s.get('class_') or '',
                     'group': ('added 2026-11' if sci in added else 'first 757') if added else '',
                     'papers_on_page': page[sci], 'confident': sure[sci],
                     'openalex_count': '' if oa is None else oa, 'recordings': recs[sci], 'rule': rule})
    order = ['neither', 'not checked yet', 'B recordings only', 'B recordings (few papers)', 'A papers']
    rows.sort(key=lambda r: (order.index(r['rule']), r['papers_on_page'], r['sci']))

    atlas.REPORTS.mkdir(exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    kinds = ('A papers', 'B recordings (few papers)', 'B recordings only', 'neither', 'not checked yet')
    print('\nrule A: at least %d communication papers (on the page, or found by OpenAlex)' % args.min)
    print('rule B: otherwise at least %d good recordings\n' % args.min_recordings)
    print('  %-14s %7s  %s' % ('', 'species', '   '.join(kinds)))
    for g in (('first 757', 'added 2026-11') if added else ()) + (None,):
        part = [r for r in rows if g is None or r['group'] == g]
        if part:
            print('  %-14s %7d  %s' % (g or 'all', len(part),
                  '   '.join('%*d' % (len(k), sum(r['rule'] == k for r in part)) for k in kinds)))
    print('\n-> %s (species meeting neither rule come first)' % OUT.relative_to(atlas.PROJ))


if __name__ == '__main__':
    main()
