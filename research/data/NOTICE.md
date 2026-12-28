# Notice: licence and attribution

**This folder is not under the MIT licence of the repository. Data: CC BY-NC 4.0. Code files in this folder: MIT.**

| Part | Licence | Full text |
|---|---|---|
| Data: every `.json` and `.jsonl.gz` file, the files of the same kind attached to a release, and the documentation in this folder | Creative Commons Attribution-NonCommercial 4.0 International | [LICENSE](LICENSE), <https://creativecommons.org/licenses/by-nc/4.0/> |
| Code: every `.py` file | MIT | [LICENSE-CODE](LICENSE-CODE) |

## The source of the data

The stories behind these data were generated from templates taken from CLUTRR:

> Koustuv Sinha, Shagun Sodhani, Jin Dong, Joelle Pineau and William L. Hamilton.
> *CLUTRR: A Diagnostic Benchmark for Inductive Reasoning from Text.* EMNLP 2019.
> <https://github.com/facebookresearch/clutrr>

CLUTRR is licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

## What we changed

- Sentence templates were extracted from CLUTRR, and the direction of their relations was corrected.
- New families and new stories were generated with these templates.
- The text was removed. Relation words, relation types and people were replaced by aliases.
- The outputs of a reader model, questions, simulated replies, graph states, answers and scores were added.

This folder holds no CLUTRR file, no template and no story text. The authors of CLUTRR did not take part in this work and do not endorse it.

## What you may do

You may share and adapt the data for **noncommercial** purposes if you give credit to CLUTRR and to this project, link the licence and say what you changed.

**Commercial use of the data needs permission of the CLUTRR rights holders.** This project cannot give it. The MIT licence of the code files does not extend to the data they read.

## Not included

- The word vectors used by the reader, and the reader's weights.
- The list that decodes the aliases.

This page is a summary and not legal advice. The licence texts decide.
