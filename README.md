# Cross-dataset evaluation of kernel-equivalent early-packet NIDS features

Code, results and manuscript for a controlled cross-dataset study of machine-learning intrusion detection on
CIC-IDS2017, CSE-CIC-IDS2018 and IoT-23. All three were re-extracted from raw packets with one extractor whose
features match an in-kernel (XDP/eBPF) detector after W = 1, 5, 10 packets, and as full flows.

The paper is in [`docs/research/paper/`](docs/research/paper/) (`main.tex`, `main.pdf`). Every number in it comes from
a file under [`docs/research/results/`](docs/research/results/), and the paths quoted in the paper refer to this
repository.

## Layout

| Path | Content |
|---|---|
| `nids/features/` | Kernel-equivalent early-window and full-flow feature extraction from pcap |
| `nids/datasets/` | PCAP extraction pipeline and label joiners (CIC-IDS2017 corrected labels, CSE-CIC-IDS2018 schedule and CNS2022 rules, IoT-23 Zeek labels, UNSW-NB15) |
| `nids/research/` | Experiments: `xdataset` (prepare, compare, calibrate, scores, manifest), FT-Transformer, port-reuse demo |
| `configs/` | Feature schema (`features/early_v1.yaml`), label taxonomy and the CSE-CIC-IDS2018 attack schedule |
| `docs/research/results/` | Archived experiment outputs (CSV/JSON) and the scripts that turn them into the paper's numbers |
| `docs/research/revision/` | Revision documents, `check_numbers.py` (paper vs. result files), `analyses.py` |
| `docs/research/*.md` | Kaggle notebook cells used for each run |
| `kaggle/dataset_manifests/` | Source and licence information for the datasets |
| `tests/unit/` | Unit tests of extraction, labels and experiments |

## Reproducing

Datasets are not redistributed; download them from their original sources (see `kaggle/dataset_manifests/`).

1. **Extract features locally** (no training): `python -m nids.datasets.extract_local ...` per dataset, then build the
   population tables with `python -m nids.research.xdataset prepare ...`.
2. **Train and evaluate on Kaggle** with the cells in `docs/research/kaggle_*_cells.md` and
   `docs/research/revision/KAGGLE_REVISION_NOTEBOOKS.md` (`xdataset compare`, `calibrate`, `scores`, `manifest`).
3. **Recompute the paper's numbers** from the archived results:
   ```bash
   python -m venv .venv && .venv/bin/pip install -e ".[research,dev]"
   .venv/bin/python docs/research/revision/check_numbers.py
   .venv/bin/python -m pytest
   ```
4. **Build the paper**: `pdflatex main && bibtex main && pdflatex main && pdflatex main` in `docs/research/paper/`.

Large per-flow score files (Parquet) are not included; their SHA-256 checksums are listed in
`docs/research/results/r1a_scores/README.md`.

The XDP/eBPF program itself is not part of this repository; the paper's kernel-feasibility figures (verifier
acceptance, per-packet program cost) were measured with it and are reported, not reproducible from this code.

## License

Apache-2.0 (see `LICENSE`).
