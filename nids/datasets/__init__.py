"""Dataset engineering: label joiners, taxonomy, leakage-safe splits, Parquet tables, provenance.

Everything here is framework-free (stdlib + numpy; pyarrow only inside the table writers) so it can be
unit-tested on Ubuntu with synthetic fixtures and imported unchanged by the Kaggle notebooks 02-05.
"""
