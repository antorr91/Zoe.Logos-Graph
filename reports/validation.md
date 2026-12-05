# Validation of the species-paper links

A random sample of up to 50 links for each group was checked by hand, blind to the group (seed 2026, data/validation_sample.json). A link is correct when the paper studies the communication (or hearing) of that species.

| Group | Checked | Correct | Precision | 95% interval (Wilson) | Not this species | Not about communication |
|---|---:|---:|---:|---|---:|---:|
| A | 4 | 4 | 100% | 51% to 100% | 0 | 0 |
| B | 6 | 6 | 100% | 61% to 100% | 0 | 0 |
| C | 6 | 6 | 100% | 61% to 100% | 0 | 0 |
| D1 | 0 | 0 |  |  | 0 | 0 |
| D2 | 0 | 0 |  |  | 0 | 0 |
| E | 0 | 0 |  |  | 0 | 0 |

A To check group (D1, D2, E) whose interval starts at 90% or more is counted as confident by assign_species.py.
Updated 2026-12-05.
