# Zoe.Logos-Graph

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24867090.svg)](https://doi.org/10.5281/zenodo.24867090)

**A comparative atlas of animal communication.**
929 species · peer-reviewed papers updated every two weeks · an interactive knowledge graph.

**The live site is available at:** https://antorr91.github.io/Zoe.Logos-Graph/outputs/index.html

---

## What this is

Zoe.Logos-Graph links species to the vocalisations they produce, the contexts in which those occur, the communicative functions they serve, and the peer-reviewed studies that document them. In the graph explorer, the literature on animal communication is presented as an explorable, comparable, and citable network.

As a researcher passionate about animal communication, I built this as a personal project, a way to share with colleagues and friends a tool for studying the field. I am open to suggestions for improvements (feel free to email me at the address below).

---

## What the current repository covers so far

- **929 species** across 9 zoological classes (Aves 369, Mammalia 245, Amphibia 122, Insecta 110, Actinopterygii 41, Reptilia 24, Cephalopoda 7, Malacostraca 7, Arachnida 4).
- **Peer-reviewed papers**, each with a DOI and an open-access flag. Only journal articles are included; preprints are excluded. The current number is on the home page of the site.
- **16 research themes** (vocal learning, referential signalling, syntax, dialects, echolocation, infrasound, alarm, cooperation, deception, multimodal signalling, parent-offspring communication, individual recognition, turn-taking, cultural transmission, emotion, and honest signalling).
- **Recordings** from Xeno-Canto, iNaturalist and GBIF, with their original licences.
- **Photos and videos** from Wikimedia Commons and iNaturalist, with their authors and licences, and links to Macaulay Library, eBird, FishBase and Animal Diversity Web.

---

## Features

- **Species Explorer**: search all species, with per-species vocalisations, contexts, functions, frequency ranges, vocal-learning status, supporting papers (with a filter for methods papers), recordings shown as spectrograms, and videos and links to other archives. Each species links to the species studied together with it and to those of the same family.
- **Taxonomy**: the atlas as a tree (class, order, family, species), sized by the number of papers; click a group to zoom in, click a species to open it.
- **Knowledge Graph**: an interactive D3 graph that can be grouped by species, order, family, communicative theme, communicative function, or by species studied in the same papers.
- **Literature view**: papers organised by research theme, with search, filtering, pagination and a separate filter for methods papers (machine learning, automatic detection, classification).
- **Species comparator**: side-by-side comparison across any of the species, with suggestions from the same family.
- **Data**: a map of research gaps (themes per zoological class) and the atlas as plain files (`papers.csv`, `species.csv`, `recordings.csv`, GraphML) for R, Python or Gephi.

---

## How the atlas stays up to date

On the 1st and 15th of every month a GitHub Action (`.github/workflows/update.yml`) runs `update_atlas.py` and publishes the result:

| step | script | what it does |
|---|---|---|
| 1 | `fetch_papers.py` | new journal articles from OpenAlex that name an atlas species and are about communication; full abstracts (OpenAlex, Europe PMC, Crossref); citation counts; GBIF synonyms |
| 2 | `assign_species.py` | decides which species each paper belongs to |
| 3 | `fetch_recordings.py` | checks the recordings and adds new ones from Xeno-Canto, iNaturalist and GBIF |
| 4 | `fetch_media.py` | a photo, up to three videos and links to other archives, for new species and every 90 days |
| 5 | `build_site.py` | home page numbers, compare, literature, graph, taxonomy and data pages, CSV exports |

A paper is shown under a species when its title or abstract **names that species** (scientific name, synonym or specific English name) and it is about communication. Links whose title names the species and says that the paper is about communication, or that were confirmed by hand or by Claude on title and abstract (`data/curation_claude.csv`), are shown as **Confident**. The others are shown under **To check**, marked as not yet verified. Papers that name no atlas species stay in the Literature view. Every paper is in `data/archive/` (16 files, so that none gets too large); its `status` says where it is shown (`species`, `general`, `pending` while the full abstract is missing, `unconfirmed` when no link is left to show, `offtopic`).

If something looks wrong during an update (for example a service is down and many papers would be lost), nothing is published and GitHub sends an e-mail about the failed run.

How the species are chosen, how papers are found and assigned, and how often the assignment is right are described in [METHODS.md](METHODS.md).

---

## How to cite

If you use Zoe.Logos-Graph in your work, please cite it as

> Torrisi, A. M. C. (2026). *Zoe.Logos-Graph: A comparative atlas of animal communication* (Version 1.0.0) [Software and data]. Zenodo. https://doi.org/10.5281/zenodo.24867090

This DOI refers to version 1.0.0. Later versions, and a DOI that covers all of them, are listed on the Zenodo page. Citation metadata are in [CITATION.cff](CITATION.cff).

---

## Author

**Antonella Torrisi**
Centre for Digital Music · Queen Mary University of London
antonellatorr91@gmail.com

## License

- **Code**: MIT License (see [LICENSE](LICENSE))
- **Curated annotations and graph structure**: CC BY 4.0
- **Audio recordings**: retain the original licenses of their source archives (Xeno-Canto, iNaturalist, GBIF and others).
- **Photos and videos**: retain the licenses of their authors, shown next to each item.
- **Paper metadata and abstracts**: bibliographic metadata come from OpenAlex (CC0). Abstracts (from OpenAlex, Europe PMC and Crossref) remain the property of their publishers and are included only for search and indexing.
