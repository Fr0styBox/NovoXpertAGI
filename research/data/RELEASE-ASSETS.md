# Release files

Three files are too large for git. They are attached to a [release of this repository](https://github.com/jalaljafari2009/NovoXpertAGI/releases), proposed tag `data-brain-01.9`. If you do not find them there, they have not been released yet. They are under CC BY-NC 4.0 like all data here, see [NOTICE.md](NOTICE.md).

| File | Bytes | SHA-256 | Needed for |
|---|---:|---|---|
| `brain-01.9-panel-21101.jsonl.gz` | 23,569,107 | `1d41e22d8867bd1a1ee6cd95c880df1de20419b7f8fd11c237f85634e7ab707b` | Brain 01.9 replay with `--main`, and the full replay. The primary reader |
| `brain-01.9-panel-22307.jsonl.gz` | 23,527,116 | `4aaa8f789a76767d34b56f58f95235c748b2f8266b85e3b42aafb730ae166865` | full replay only. Second reader |
| `brain-01.9-panel-23509.jsonl.gz` | 23,307,212 | `175e8d3d91f833558a3294992f6081d1918016942a400b85c152ef5a8eeb60eb` | Brain 01.9 replay with `--main` (weakest-link recheck), and the full replay. Third reader |

Each file holds one line per story, 3,560 lines: the links that one training seed of the reader found, with every positive score. The fields are in [FIELDS.md](FIELDS.md#brain-019).

**Everything else works without them.** `check_data.py`, the replays of Brain 01.7 and 01.8 and `replay_study.py brain-01.9 --tables-only` use only files in this folder.

```sh
python replay_study.py brain-01.9 --main --assets FOLDER_WITH_THE_FILES
```

The script checks the digests before it starts and names any file that is missing.

The digests are of the compressed files. The uncompressed content has the digests listed for `data/panel-*.jsonl` in the [records](../records/DATA.md).
