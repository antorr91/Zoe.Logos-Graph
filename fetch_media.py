#!/usr/bin/env python3
"""
fetch_media.py - Zoe.Logos-Graph

For every species, once (and again after 90 days), it looks for

  1. the identifiers of the species in other databases, on Wikidata (the item of the
     English Wikipedia article, read with the MediaWiki API, the same servers as
     Wikipedia): P18 image, P373 Wikimedia Commons category, P3444 eBird (Macaulay
     Library), P4024 Animal Diversity Web, P938 FishBase
  2. a photo of good quality, in this order: the photo at the top of the Wikipedia
     article, the Wikidata image, the iNaturalist photo of the species. A photo is
     taken only if it is on Wikimedia Commons (free licence) or has a Creative Commons
     licence on iNaturalist, is at least 500 pixels wide, is a JPEG, and its file name
     does not say map, range, drawing, skull, egg, specimen and similar
  3. up to 3 videos from Wikimedia Commons ("Videos of <species>"): at least 640 x 360
     pixels, with sound, between 5 seconds and 10 minutes; videos whose title or
     description speaks of calls, song or displays come first
  4. for fish, how many sound recordings FishBase has

Nothing is downloaded: the site shows images and videos from their own sites, with
the author and the licence. The results go into the species page (fields img, img_l,
img_src, img_credit, img_page, videos, links, media_checked). If a service does not
answer, that species is left as it was and is tried again at the next run.

  python fetch_media.py             species not checked yet, or checked over 90 days ago
  python fetch_media.py --all       every species again
  python fetch_media.py --limit 20  at most 20 species, those never checked first (a test;
                                    update_atlas.py uses --limit 300)
"""
import re, time, html, argparse, datetime
from urllib.parse import quote, unquote, urlencode
from urllib.request import Request, urlopen
import atlas

ap = argparse.ArgumentParser()
ap.add_argument('--all', action='store_true')
ap.add_argument('--limit', type=int, default=0)
ap.add_argument('--days', type=int, default=90, help='check a species again after this many days')
args = ap.parse_args()

WIKIPEDIA_API = 'https://en.wikipedia.org/w/api.php?'
WIKIDATA_API = 'https://www.wikidata.org/w/api.php?'
COMMONS = 'https://commons.wikimedia.org/w/api.php?'
WIKIPEDIA = 'https://en.wikipedia.org/api/rest_v1/page/summary/'
INAT = 'https://api.inaturalist.org/v1/taxa?'
FISHBASE = 'https://www.fishbase.se/physiology/FishSoundsList.php?id=%s'

# file names that are not photos of the living animal
NOT_PHOTO = re.compile(r'\b(?:maps?|ranges?|distribution|skulls?|skeletons?|bones?|drawings?|illustrations?|'
                       r'plates?|diagrams?|eggs?|specimens?|museum|taxiderm\w*|mounted|stuffed|stamps?|coins?|'
                       r'logos?|footprints?|scat|droppings?|charts?|sonograms?|spectrograms?|caricatures?|'
                       r'paintings?|sketch\w*|engravings?|lithograph\w*|fossils?|dissect\w*)\b', re.I)
PHOTO_TYPES = ('image/jpeg', 'image/webp')
CC = ('cc0', 'cc-by', 'cc-by-sa', 'cc-by-nc', 'cc-by-nc-sa', 'cc-by-nd', 'cc-by-nc-nd')
COMM_WORDS = re.compile(r'\b(?:calls?|calling|songs?|singing|sings|vocal\w*|display\w*|courtship|courting|'
                        r'howl\w*|roar\w*|croak\w*|chirp\w*|barking|barks|alarm|duet\w*|chorus\w*|whistl\w*|'
                        r'grunt\w*|trill\w*|hoot\w*|bugl\w*|rutting|stridulat\w*|drumming|communicat\w*)\b', re.I)


FAILED = [0]                   # requests that got no answer (not "nothing found")


def get(url, **kw):
    d = atlas.get_json(url, **kw)
    if d is None:
        FAILED[0] += 1
    return d


def get_text(url):
    try:
        with urlopen(Request(url, headers={'User-Agent': atlas.UA}), timeout=40) as r:
            return r.read().decode('utf-8', 'replace')
    except Exception:
        return None


def words(name):
    """a file name as words: Parus_major-range.map.png -> Parus major range map png"""
    return re.sub(r'[_\-.,()]+', ' ', name or '')


def plain(s):
    """text from the HTML of Commons metadata"""
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()


# ── 1. Wikidata ──────────────────────────────────────────────────────────

def claim_value(claims):
    """the value of a Wikidata statement: the preferred one, else the first one not deprecated"""
    best = None
    for c in claims or []:
        v = ((c.get('mainsnak') or {}).get('datavalue') or {}).get('value')
        if v is None or c.get('rank') == 'deprecated':
            continue
        if c.get('rank') == 'preferred':
            return v
        if best is None:
            best = v
    return best


def same_taxon(sci, claims):
    """the Wikidata item is about this species: one of its taxon names (P225) has the same
    epithet (first 5 letters, so that fimbriata and fimbriatus, or sibilatrix and
    sibillatrix, still match)"""
    ep = sci.split()[-1].lower()[:5]
    for c in claims.get('P225') or []:
        v = ((c.get('mainsnak') or {}).get('datavalue') or {}).get('value')
        if isinstance(v, str) and v.split() and v.split()[-1].lower()[:5] == ep:
            return True
    return False


def wikidata(part):
    """{scientific name: {lead, image, commons, ebird, adw, fishbase}} for up to 50 species:
    the photo at the top of their English Wikipedia article (free files only) and the
    identifiers on the Wikidata item of the article. None if a service did not answer."""
    titles = {}
    for s in part:
        if s.get('wiki'):
            titles.setdefault(s['wiki'].replace('_', ' '), []).append(s['sci'])
    if not titles:
        return {}
    data = get(WIKIPEDIA_API + urlencode({'action': 'query', 'format': 'json', 'redirects': 1,
                                           'prop': 'pageprops|pageimages', 'ppprop': 'wikibase_item',
                                           'piprop': 'original', 'pilicense': 'free', 'pilimit': 50,
                                           'titles': '|'.join(titles)}))
    if data is None:
        return None
    q = data.get('query') or {}
    final = {t: t for t in titles}                    # the title asked for -> the page it leads to
    for n in (q.get('normalized') or []) + (q.get('redirects') or []):
        for t, cur in final.items():
            if cur == n['from']:
                final[t] = n['to']
    pages = {p.get('title'): p for p in (q.get('pages') or {}).values()}
    out, qids = {}, {}
    for t, scis in titles.items():
        p = pages.get(final[t]) or {}
        src = (p.get('original') or {}).get('source') or ''
        lead = unquote(src.rsplit('/', 1)[-1]) if '/wikipedia/commons/' in src else None
        qid = (p.get('pageprops') or {}).get('wikibase_item')
        for sci in scis:
            out[sci] = {'lead': lead} if lead else {}
            if qid:
                qids[sci] = qid
    if not qids:
        return out
    data = get(WIKIDATA_API + urlencode({'action': 'wbgetentities', 'format': 'json', 'props': 'claims',
                                          'ids': '|'.join(sorted(set(qids.values())))}))
    if data is None:
        return None
    entities = data.get('entities') or {}
    for sci, qid in qids.items():
        claims = (entities.get(qid) or {}).get('claims') or {}
        if not same_taxon(sci, claims):               # the article is about a genus, a group...
            continue
        for key, prop in (('image', 'P18'), ('commons', 'P373'), ('ebird', 'P3444'),
                          ('adw', 'P4024'), ('fishbase', 'P938')):
            v = claim_value(claims.get(prop))
            if isinstance(v, str) and v:
                out[sci][key] = v
    return out


# ── 2. photo ─────────────────────────────────────────────────────────────

def commons_info(titles, width):
    """imageinfo of Commons files: {title: info}; info has url, thumb, width, height, mime,
    duration, licence, artist, description, silent (in 'Videos without audio')"""
    out = {}
    for i in range(0, len(titles), 40):
        part = titles[i:i + 40]
        data = get(COMMONS + urlencode({
            'action': 'query', 'format': 'json', 'titles': '|'.join(part), 'prop': 'imageinfo|categories',
            'iiprop': 'url|size|mime|extmetadata|metadata', 'iiurlwidth': width,
            'clcategories': 'Category:Videos without audio', 'redirects': 1}))
        query = (data or {}).get('query') or {}
        alias = {}                                    # the title asked for -> the title answered
        for n in (query.get('normalized') or []) + (query.get('redirects') or []):
            alias[n['to']] = alias.get(n['from'], n['from'])
        pages = query.get('pages') or {}
        for p in pages.values():
            ii = (p.get('imageinfo') or [None])[0]
            if not ii or 'missing' in p:
                continue
            meta = ii.get('extmetadata') or {}
            dur = ii.get('duration')
            for m in ii.get('metadata') or []:
                if not dur and m.get('name') in ('length', 'playtime_seconds', 'duration'):
                    try:
                        dur = float(m.get('value'))
                    except (TypeError, ValueError):
                        pass
            out[p['title']] = out[alias.get(p['title'], p['title'])] = {
                'url': ii.get('url'), 'page': ii.get('descriptionurl'), 'thumb': ii.get('thumburl'),
                'width': ii.get('width') or 0, 'height': ii.get('height') or 0, 'mime': ii.get('mime') or '',
                'duration': dur, 'silent': bool(p.get('categories')),
                'licence': plain((meta.get('LicenseShortName') or {}).get('value')),
                'artist': plain((meta.get('Artist') or {}).get('value'))[:80],
                'description': plain((meta.get('ImageDescription') or {}).get('value'))[:300]}
        time.sleep(0.2)
    return out


def larger(thumb, width):
    """the same Commons thumbnail at another width"""
    return re.sub(r'/(\d+)px-', '/%dpx-' % width, thumb, count=1) if thumb else thumb


def photo_from_commons(files):
    """the first good photo among Commons file names, or None"""
    files = [f for f in files if f]
    if not files:
        return None
    asked = ['File:' + f.replace('File:', '').replace('_', ' ') for f in files]
    info = commons_info(asked, 500)
    for f in asked:
        i = info.get(f)
        if not i or i['mime'] not in PHOTO_TYPES or i['width'] < 500 or NOT_PHOTO.search(words(f)):
            continue
        return {'img': i['thumb'] or i['url'],
                'img_l': larger(i['thumb'], 960) if i['width'] >= 960 else i['url'],
                'img_src': 'Wikimedia Commons', 'img_page': i['page'],
                'img_credit': ', '.join(x for x in (i['artist'], i['licence']) if x)}
    return None


def wikipedia_file(wiki):
    """the file name of the photo at the top of the Wikipedia article, if it is on Commons"""
    if not wiki:
        return None
    d = get(WIKIPEDIA + quote(wiki.replace(' ', '_'), safe=''), missing_ok=True) or {}
    src = (d.get('originalimage') or {}).get('source') or ''
    if '/wikipedia/commons/' not in src:                # local (non-free) files are left out
        return None
    return unquote(src.rsplit('/', 1)[-1])


def photo_from_inaturalist(sci):
    time.sleep(1)                                     # iNaturalist asks for at most 1 request a second
    data = get(INAT + urlencode({'q': sci, 'rank': 'species,subspecies,variety', 'per_page': 5}))
    for t in (data or {}).get('results') or []:
        if (t.get('name') or '').lower() != sci.lower():
            continue
        ph = t.get('default_photo') or {}
        dims = ph.get('original_dimensions') or {}
        if (ph.get('license_code') or '') not in CC or (dims.get('width') or 500) < 500 or not ph.get('medium_url'):
            return None
        return {'img': ph['medium_url'], 'img_l': ph['medium_url'].replace('/medium.', '/large.'),
                'img_src': 'iNaturalist', 'img_page': 'https://www.inaturalist.org/taxa/%s' % t.get('id'),
                'img_credit': ph.get('attribution') or ph.get('license_code')}
    return None


# ── 3. videos ────────────────────────────────────────────────────────────

def videos(sci, commons_cat):
    cats = ['Videos of ' + sci] + (['Videos of ' + commons_cat] if commons_cat and commons_cat != sci else [])
    titles = []
    for c in cats:
        data = get(COMMONS + urlencode({'action': 'query', 'format': 'json', 'list': 'categorymembers',
                                                   'cmtitle': 'Category:' + c, 'cmtype': 'file', 'cmlimit': 100}))
        titles += [m['title'] for m in ((data or {}).get('query') or {}).get('categorymembers') or []]
        time.sleep(0.2)
    titles = list(dict.fromkeys(titles))
    if not titles:
        return []
    good = []
    for t, i in commons_info(titles, 500).items():          # 500 and 960 are standard Wikimedia thumbnail widths
        long_side, short_side = max(i['width'], i['height']), min(i['width'], i['height'])
        if not i['mime'].startswith('video/') or long_side < 640 or short_side < 360 or i['silent']:
            continue
        if i['duration'] is not None and not 5 <= i['duration'] <= 600:
            continue
        name = re.sub(r'\.(webm|ogv|ogg|mpg|mpeg)$', '', t.replace('File:', ''), flags=re.I)
        good.append({'title': name[:120], 'page': i['page'], 'thumb': i['thumb'], 'w': i['width'], 'h': i['height'],
                     'dur': round(i['duration']) if i['duration'] else None, 'licence': i['licence'],
                     'artist': i['artist'], 'comm': bool(COMM_WORDS.search(name + ' ' + i['description']))})
    good.sort(key=lambda v: (not v['comm'], -max(v['w'], v['h'])))
    return good[:3]


# ── 4. FishBase sounds ───────────────────────────────────────────────────

def fishbase_sounds(fb_id):
    page = get_text(FISHBASE % fb_id)
    m = re.search(r'\bn\s*=\s*(\d+)', page or '')
    return int(m.group(1)) if m else None


def main():
    html_text, species, eq, end = atlas.load_species()
    limit_day = (datetime.date.today() - datetime.timedelta(days=args.days)).isoformat()
    todo = [s for s in species if args.all or (s.get('media_checked') or '') < limit_day]
    todo.sort(key=lambda s: s.get('media_checked') or '')       # never checked first, then the oldest
    if args.limit:
        todo = todo[:args.limit]
    if not todo:
        print('media: every species was checked in the last %d days' % args.days)
        return
    print('media: %d species to check' % len(todo))

    ids, no_wd = {}, set()
    for i in range(0, len(todo), 50):
        part = todo[i:i + 50]
        got = wikidata(part)
        if got is None:
            no_wd.update(s['sci'] for s in part)
        else:
            ids.update(got)
        time.sleep(0.5)
    if no_wd:
        print('Wikipedia or Wikidata did not answer for %d species: photos and videos without them, '
              'links at the next run' % len(no_wd))

    n_img, n_vid, by_src, retry, later = 0, 0, {}, [], []
    for k, s in enumerate(todo, 1):
        failed_before = FAILED[0]
        d = ids.get(s['sci']) or {}
        lead = d.get('lead') if s['sci'] not in no_wd else wikipedia_file(s.get('wiki'))
        ph = photo_from_commons([lead, d.get('image')]) or photo_from_inaturalist(s['sci'])
        vids = videos(s['sci'], d.get('commons'))
        links = {k2: d[k2] for k2 in ('ebird', 'adw', 'fishbase') if d.get(k2)}
        if links.get('fishbase'):
            n = fishbase_sounds(links['fishbase'])
            if n:
                links['fishbase_sounds'] = n
        if FAILED[0] > failed_before:                 # a service did not answer: keep what there was
            retry.append(s['sci'])
            if len(retry) >= 50 and len(retry) * 2 > k:
                print('too many services not answering: stop (the species done so far are saved)')
                break
            continue
        partial = s['sci'] in no_wd                  # without Wikidata: never lose what there was
        if ph or not partial:
            for f in ('img', 'img_l', 'img_src', 'img_page', 'img_credit'):
                s.pop(f, None)
        if ph:
            s.update(ph)
            n_img += 1
            by_src[ph['img_src']] = by_src.get(ph['img_src'], 0) + 1
        if vids or not partial:
            s['videos'] = vids
        n_vid += bool(vids)
        if partial:                                   # photo and videos saved, links next time
            later.append(s['sci'])
        else:
            s['links'] = links
            s['media_checked'] = atlas.today()
        if k % 50 == 0:
            atlas.save_species(html_text, species, eq, end)        # saved as it goes
            print('  %d/%d' % (k, len(todo)))
        time.sleep(0.2)
    atlas.save_species(html_text, species, eq, end)
    done = [s for s in todo if s.get('media_checked') == atlas.today()]
    print('media: %d species checked; photos for %d (%s), videos for %d'
          % (len(done), n_img, ', '.join('%s %d' % kv for kv in sorted(by_src.items())) or 'none', n_vid))
    if retry:
        print('no answer from a service for %d species: they are tried again at the next run' % len(retry))
    if later:
        print('%d species have their photo and videos, and get their links at the next run' % len(later))
    print('without a good photo: %s' % (', '.join(s['sci'] for s in done if not s.get('img'))[:600] or 'none'))


if __name__ == '__main__':
    main()
