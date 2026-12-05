# Methods

How Zoe.Logos-Graph chooses its species, finds the papers about them, decides which paper belongs to which species, and measures how often it is right. Every step is done by the scripts in this repository, and every number quoted here can be recomputed from `data/` and `reports/`.

## 1. Which species are in the atlas

A species belongs in the atlas when it meets one of two rules.

- **Rule A, literature.** At least 5 journal articles on its communication can be found in the open literature (OpenAlex or Europe PMC).
- **Rule B, recordings.** Otherwise, at least 5 good recordings (section 7). These species are shown with the label *recordings only*, they are not counted in the comparisons between themes and classes, and their page says that no study of their communication was found yet.

`check_species.py` applies both rules to every species and writes `reports/species_check.csv`. Species that meet neither rule are listed first and are reviewed by hand. Nothing is removed automatically.

How the species entered the atlas.

- The first 757 species were chosen by hand among the species well represented in sound archives, mostly Xeno-Canto, and among those often studied in animal communication research. There was no written protocol at the time, so the rules above were applied to them afterwards, with the same scripts.
- From November 2026 a species is added only if it already meets rule A before it enters (`seed_species.py --min-papers 5`). The 122 species added that month were chosen among well-studied species and passed this check.
- In December 2026 the archive itself was used to find missing species. The scientific names that appear in communication papers but not in the atlas were counted, and the most frequent ones (about 50) were added after the same check. Species that appear only as predators or stimuli in experiments, plants and microbes were left out.

The atlas is therefore a selection, not a census. The counts by class, order or family describe this selection, not the animal kingdom.

## 2. Names

A paper can name a species in many ways, and all of them are searched and recognised.

- The scientific name of the atlas, checked against GBIF and the reference list of each group (see below).
- Older names and synonyms from GBIF, plus synonyms added by hand in `data/synonyms.json` (for example *Chelus fimbriatus* for *Chelus fimbriata*).
- Other spellings of the same name. The Latin ending changes with the gender of the genus (*fimbriata*, *fimbriatus*) and names ending in *-ii* are often written with one *i* (*Pseudacris clarkii*, *P. clarki*). These variants are generated automatically and used only when no other species uses them.
- The abbreviated form (*P. major*), only when no other genus with the same initial is named in the same text.
- Specific English common names (*great tit*), and everyday words (*chick*, *cattle*) only when the text names no species more precisely.

The names themselves are checked with `check_names.py`, which compares every scientific name with the GBIF Backbone Taxonomy and lists the names that GBIF knows only with another spelling, the names that GBIF treats as synonyms of another accepted name, the doubtful names and the unknown ones (`reports/names_check.csv`). Nothing changes automatically, because GBIF is not the reference for every group and taxonomic authorities do not always agree. Each change is decided by hand, following the reference list of the group: the IOC World Bird List for birds, Amphibian Species of the World for amphibians, the Mammal Diversity Database for mammals (Bats of the World for bats), Eschmeyer's Catalog of Fishes for fishes and WoRMS for marine invertebrates. A change is made with `rename_species.py`, which keeps the old name as a synonym, so that the papers using it are still found. A name kept on purpose against GBIF is listed with its reason in `data/names_kept.csv`. Domestic forms (*Gallus gallus domesticus*, *Canis lupus familiaris*) are kept on purpose, because many studies are about them.

In December 2026 six species were renamed. *Phylloscopus sibillatrix* became *P. sibilatrix*, the spelling of the IOC list and of most papers (GBIF uses *sibillatrix*, the original spelling of 1792, which is still searched). *Hyla chrysoscelis* became *Dryophytes chrysoscelis*, *Pomacentrus partitus* became *Stegastes partitus*, *Tarsius syrichta* became *Carlito syrichta*, *Megaderma lyra* became *Lyroderma lyra* and *Sepia apama* became *Ascarosepion apama*. Two names were kept against GBIF: *Litoria caerulea*, moved to *Pelodryas* by Amphibian Species of the World in 2025, a change the Australian Faunal Directory has not followed yet, and *Tapirus indicus*, kept by the Mammal Diversity Database. Eight English names were also corrected (typos, a Spanish name, and the name of another species, which had brought a paper on the green and golden bell frog to the growling grass frog).

## 3. Finding the papers

Papers are searched in OpenAlex, in the title and abstract, with the names of the species combined with words of communication, following the lists of section 5. A paper must contain a clear word (vocalisation, call, song, playback, echolocation, hearing, communication and others), or an ambiguous word (acoustic, pheromone, mimicry, display, "alarm signal", "chemical signal" and others) together with a word of communication (communication, sender, receiver, signaller), or a behaviour (mate choice, territorial, social cohesion and others) together with a word of communication or the word signal.

1. **Deep search**, once per species, for the 1,000 most cited matching works of any year.
2. **Update search**, every two weeks, for the works published since the previous update (with 60 days of overlap, because OpenAlex adds papers late).
3. **Wide search** for species with fewer than 5 papers, with all names, including older names, other spellings and common names.
4. **Title search** for species with no papers, with the names alone, in the title, without the communication terms.
5. **Europe PMC** for species with no papers, with the names and the communication terms in title or abstract (no key needed, many zoology and veterinary journals).

Searches 3 to 5 are repeated whenever the names of a species change. Abstracts come from OpenAlex, Europe PMC and Crossref. Only journal articles with a DOI are kept (no preprints, errata, comments or book reviews).

## 4. Which species a paper may belong to

`assign_species.py` judges every paper again at each update, from its title and abstract, so an old mistake cannot stay.

1. The paper must be about communication or hearing. It uses communication terms, and its main topic is not one of the excluded ones (biochemistry of the signal, engineering uses of "signal", hearing loss in humans, and similar).
2. If species are named in the title, the paper goes to those species (at most 6).
3. Otherwise it goes to the species named in the abstract, if the title is also about communication. Species mentioned in passing (named far less often than the main one) are not counted, and an abstract naming more than 5 species is treated as general literature.
4. Corrections made by hand in `data/curation.csv` always win. The checks made by Claude on title and abstract (`data/curation_claude.csv`, section 5) count where the hand corrections say nothing.

These are candidate links. Section 5 says which of them are shown.

## 5. What is shown, and how it is measured

Every species-paper link gets a group, from its title and abstract. Whether a title is about communication is decided with four lists of words (`atlas.py`, lists `CLEAR`, `AMBIGUOUS`, `BEHAVIOUR`, `COMMUNICATION`).

| Words | Examples | Count when |
|---|---|---|
| Clear | vocalisation, song, call, duet, playback, echolocation, stridulation, sound production, hearing, auditory, audiogram, communication, gesture, scent marking | always |
| Ambiguous | acoustic, sound, noise, clicks, sonar, pheromone, mimicry, display, alarm, courtship, begging, the "... signal" phrases (sexual, alarm, warning, chemical, vibrational, honest signal) | the title or abstract also has a word of communication |
| Behaviour | attraction, mate choice, social cohesion, territorial, aggression, affiliation, pair bond, individual recognition, cooperation, antipredator | the title or abstract also has a word of communication, or the word signal |
| Communication | communication, sender, receiver, signaller, eavesdropping, and every clear word | |

Ambiguous words are also used outside communication. "Alarm signal" is also a signal of the immune system, "warning signal" also a sign of an ecological collapse, "acoustic" also describes fish tracking with acoustic tags and echosounder surveys, "pheromone" also the chemistry of a molecule or a pest trap. Technical uses of this kind (acoustic telemetry, echosounders, fisheries acoustics, receiver operating characteristic, signal-to-noise ratio, early warning signals, cell signalling) are removed before the check. Only the title and abstract are read, not the full text.

| Group | Rule | On the site |
|---|---|---|
| A | species in the title + a clear word in the title | Confident |
| B | species in the title + an ambiguous word in the title, with a word of communication | Confident |
| C | species in the title + a behaviour in the title, with a word of communication or signal | Confident |
| F | confirmed by hand | Confident |
| G | confirmed by Claude on title and abstract (`data/curation_claude.csv`) | Confident |
| D1 | species in the title + an ambiguous word or a behaviour, not confirmed | To check |
| D2 | as D1, in a clinical, veterinary or toxicology study | To check |
| E | species named only in the abstract | To check |
| D3 | species in the title, no word of communication in the title | not shown (kept in the archive) |

Links under To check are shown apart, under the To check button of the evidence tab of the species page, with a note saying that they were found automatically and are not yet checked by hand. A link confirmed by hand (`make_review.py`) becomes F, a link rejected by hand leaves the site.

In December 2026 every link under To check and every excluded link (D3) was read again, title and abstract, by Claude (Claude Opus 5.5, Anthropic), following written rules. A link was judged correct when the paper studies the communication or the hearing of that species, as sender, receiver or eavesdropper, including how signals are produced and perceived, their nervous and hormonal bases, their development and their use in applied work (for example the response of a pest to its own pheromone). A link was judged wrong when the species is only cited (in a comparison or a list, as a stimulus played to another species, or as a name shared with an algorithm, a place, a person or another species) or when the paper studies the species but not its communication (monitoring of presence or numbers from its calls, sonar and fisheries acoustics, tags and telemetry, the effects of noise, deterrents, physiology, ecology). The decisions are in `data/curation_claude.csv`, with the same columns as `data/curation.csv` and a note giving the reason. A link judged correct becomes G and is shown as Confident. A link under To check judged wrong leaves the species page, and a paper left without species is kept in the archive but shown on no page. A D3 link judged wrong stays excluded. The hand corrections in `data/curation.csv` always win, and deleting `data/curation_claude.csv` brings back the previous links at the next update. By 5 December 2026 all 9,218 links had been read (1,869 D3 links and 7,349 To check links). 6,346 were judged correct, among them 1,047 D3 links, which are now shown, and 2,050 To check links were removed. 71% of D1, 62% of D2, 73% of E and 56% of D3 links were correct. Since then no link is left under To check, and the links found by later updates are D1, D2 or E again until they are checked. These decisions have not yet been checked by hand on a random sample.

The precision of each group is measured on a fixed random sample of 50 links per group (A, B, C, D1, D2, E; `make_review.py --validate`, seed 2026), checked by hand without knowing the group of each link. A link is correct when the paper studies the communication or the hearing of that species. The results, with 95% Wilson intervals, are in `reports/validation.md`. A To check group whose interval starts at 90% or above becomes Confident as a whole.

## 6. Research themes

Each paper is given one or more of 16 themes (vocal learning, alarm calls, individual recognition, echolocation, multimodal signalling and others) by keyword rules on the title and abstract. A paper can have several themes, and more than half of the papers match none, so the theme counts describe only part of the literature. The themes have not been validated yet.

## 7. Recordings

Recordings come from Xeno-Canto (quality A and B only, a call type the recordist is sure of, no unattended recorders), iNaturalist (observations with sound, casual ones excluded) and sound archives published in GBIF (Creative Commons licences). Each recording must be identified as the same species or a synonym. The audio files are not copied. The atlas links to the original archive and credits the recordist. The best recordings are shown first, and recordings of archives that no longer answer are removed only when the archive itself says the file is gone.

## 8. Photos, videos and other resources

`fetch_media.py` chooses one photo per species, up to three videos and links to other resources, for every new species and again every 90 days (at most 300 species per update). Nothing is copied. The site shows each file from its own archive, with the author and the licence.

- **Photo.** The first that passes the checks among the photo at the top of the English Wikipedia article, the image chosen on Wikidata and the photo of the species on iNaturalist. A photo must have a free licence (Wikimedia Commons, or Creative Commons on iNaturalist), be at least 500 pixels wide and be a JPEG or WebP file, and its file name must not describe a map, a range, a drawing, a skull, an egg, a museum specimen or similar.
- **Videos.** From the Wikimedia Commons category "Videos of" the species, at least 640 × 360 pixels, with sound (videos in the category "Videos without audio" are left out), between 5 seconds and 10 minutes. Videos whose title or description speaks of calls, song, displays or communication are shown first.
- **Links.** The identifiers of the species in other databases come from Wikidata: Macaulay Library and eBird (Cornell Lab of Ornithology, videos and sound recordings with the best rated first), FishBase (with the number of sound recordings it holds for the species) and Animal Diversity Web.

Videos and links are shown at the bottom of the media tab of each species page. The checks remove the worst files, but they do not guarantee that a video shows communication. If a service does not answer, the species keeps what it had and is tried again at the next update.

## 9. Known limits

- **Coverage.** OpenAlex and Europe PMC cover English-language and biomedical journals best. Older papers, books and regional journals are often missing.
- **Modality.** The search terms favour acoustic communication. Chemical, tactile, electric and visual signalling are probably undercounted.
- **Gaps are not effort.** A species with few papers may be little studied, or studied in sources the atlas does not reach.
- **Taxonomy.** Recent splits and lumps are not handled automatically. A paper using an old name for a species that was later split may go to only one of the new species.
- **Keywords.** Topic and theme decisions are made by keyword rules, or for the links checked by Claude by reading the title and abstract, never the full paper. The error rate of the rules is what section 5 measures.

## 10. Updates and reproducibility

The atlas is rebuilt on the 1st and the 15th of every month by a GitHub Action (papers, links, recordings, and photos and videos for new species or after 90 days), which does not publish if the number of species changes or if papers or recordings drop by more than 20%. OpenAlex allows a limited number of searches a day. When they run out, the next update goes on from the species where the last one stopped, and species never searched in depth (the new ones) always come first. Every paper ever judged is kept in `data/archive/` with the decision and its reason, the changes of each update are in `reports/attribution_changes.csv`, the hand corrections are in `data/curation.csv` and the checks by Claude in `data/curation_claude.csv`.
