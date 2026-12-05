#!/usr/bin/env python3
"""
rename_species.py - Zoe.Logos-Graph

Gives a species its correct or current scientific name everywhere:
the species page, data/synonyms.json (the old name becomes a synonym, so papers that
use it are still found), data/curation.csv, data/curation_claude.csv and the counts
of check_species.py.
Papers are assigned again at the next update.

  python rename_species.py "Phylloscopus sibillatrix" "Phylloscopus sibilatrix"
  python rename_species.py OLD NEW --dry-run

The address of the species page changes with the name (species_explorer.html#new_name).
If the new name is already an atlas species, nothing is done: the two would have to be
merged by hand.
"""
import csv, argparse
import atlas

ap = argparse.ArgumentParser()
ap.add_argument('old')
ap.add_argument('new')
ap.add_argument('--dry-run', action='store_true')
args = ap.parse_args()


def main():
    old, new = args.old.strip(), args.new.strip()
    html, species, eq, end = atlas.load_species()
    by = {s['sci']: s for s in species}
    if old not in by:
        raise SystemExit('"%s" is not an atlas species: nothing changed' % old)
    if new in by:
        raise SystemExit('"%s" is already an atlas species: nothing changed (merge them by hand)' % new)

    s = by[old]
    s['sci'] = new
    if (s.get('xc') or '') in ('', old):
        s['xc'] = new

    syn = atlas.read_json(atlas.SYNONYMS, {})
    manual = syn.setdefault('manual', {})
    names = [n for n in manual.pop(old, []) + [old] if n != new]
    manual[new] = sorted(set(manual.get(new, []) + names))
    for part in ('gbif', 'common_names'):
        d = syn.get(part) or {}
        if old in d:
            d[new] = d.pop(old)
    plain = syn.get('plain_names') or {}
    if old in plain:
        plain[new] = plain.pop(old)
    for form, d in (syn.get('domestic_forms') or {}).items():
        if d.get('to') == old:
            d['to'] = new
    dom = syn.get('domestic_forms') or {}
    if old in dom:
        dom[new] = dom.pop(old)

    tables = {}                                    # file -> (columns, rows, rows changed)
    for path in (atlas.CURATION, atlas.CURATION.with_name('curation_claude.csv')):
        if path.exists():
            with open(path, encoding='utf-8-sig', newline='') as f:
                reader = csv.DictReader(f)
                rows, changed = [], 0
                for r in reader:
                    if (r.get('species') or '').strip() == old:
                        r['species'] = new
                        changed += 1
                    rows.append(r)
                tables[path] = (reader.fieldnames, rows, changed)

    check = atlas.read_json(atlas.PROJ / 'data' / 'species_check.json', {})
    if old in check:
        check[new] = check.pop(old)

    print('%s -> %s: species page, synonyms (old name kept as synonym), ' % (old, new)
          + ', '.join('%d rows of %s' % (t[2], path.name) for path, t in tables.items()))
    if args.dry_run:
        print('dry run: nothing written')
        return
    atlas.save_species(html, species, eq, end)
    atlas.write_json(atlas.SYNONYMS, syn)
    for path, (fields, rows, changed) in tables.items():
        if changed:
            with open(path, 'w', encoding='utf-8', newline='') as f:
                w = csv.DictWriter(f, fieldnames=fields)
                w.writeheader()
                w.writerows(rows)
    if check:
        atlas.write_json(atlas.PROJ / 'data' / 'species_check.json', check)
    print('done. At the next update (python update_atlas.py) the papers are searched and assigned again with the new name.')


if __name__ == '__main__':
    main()
