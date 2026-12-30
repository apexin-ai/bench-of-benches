"""Standalone deterministic pre-agent environment de-leakage transforms for
Terminal-Bench-Science v0.1.0 (f81afac4).

Covers the 3 image-baked data-leakage tasks:
  - variable-star-vetting
  - ambient-rna-correction
  - clinical-metadata-recovery
"""

from __future__ import annotations

import gzip
import hashlib
import math
import os
from pathlib import Path
import random
import tempfile
from typing import Any
import zlib

UPSTREAM_BASE_COMMIT = "f81afac4f11048e77a15dfc8fb1dbfb897fea0ce"
ENV_TASK_ID_VAR = "TBS_DELTA_ENV_TASK_ID"
RECEIPT_SCHEMA = "tbs.env.delta.receipt.v1"
RECEIPT_FILENAME = "tbs_env_delta_receipt.json"
RECEIPT_STDOUT_PREFIX = "TBS_ENV_DELTA_RECEIPT:"
DEFAULT_DATA_DIR = "/root/data"
DEFAULT_SENTINEL_PATH = "/run/.tbs_env_delta_applied"

VARIABLE_STAR_SEED = 2026122901
VARIABLE_STAR_OFFSET_MIN = -1500.0
VARIABLE_STAR_OFFSET_MAX = 1500.0
VARIABLE_STAR_TARGET_COUNT = 100

AMBIENT_RNA_SEED = 2026122902
AMBIENT_RNA_NUM_GENES = 3000

CLINICAL_METADATA_SEED = 2026122903
CLINICAL_METADATA_COHORT_F_COUNT = 45

SUPPORTED_ENV_TASKS: frozenset[str] = frozenset(
    {
        "ambient-rna-correction",
        "clinical-metadata-recovery",
        "variable-star-vetting",
    }
)

# Exact upstream v0.1.0 (f81afac4f11048e77a15dfc8fb1dbfb897fea0ce) input hashes
# verified before any mutation (blocks image drift and double execution).
PINNED_BEFORE_HASHES: dict[str, dict[str, str]] = {
    "variable-star-vetting": {
        "target_1.csv": "824d2c596c19d01f0c85ac79e5ff692a4ea4bfa3c2e500eddbd50bbdeb99f4c0",
        "target_2.csv": "fe6bbfafaa3332dc3ccceea63ec2a86bd04d7e97ee217222db6c9ad7c1b54951",
    },
    "ambient-rna-correction": {
        "raw_feature_bc_matrix/features.tsv.gz:uncompressed": (
            "d213cc4e05c7aa2d93ebc9f35718c4572d4089f3d9fff70cc35277c915360b5a"
        ),
        "filtered_feature_bc_matrix/features.tsv.gz:uncompressed": (
            "d213cc4e05c7aa2d93ebc9f35718c4572d4089f3d9fff70cc35277c915360b5a"
        ),
    },
    "clinical-metadata-recovery": {
        "blinded_samples.tsv": (
            "3c4e2838a54df00a65c541effba1587537154e8185365aa2f832847ffcb5c435"
        ),
        "expression/cohort_F.tsv.gz:uncompressed": (
            "11e27d131f1897f1e97625fe0ab4b5b5a9e51a62d3c2f2028fd1db45c7b4a486"
        ),
    },
}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _atomic_write_bytes(path: Path, data: bytes, mode: int = 0o644) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.tbs-", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _verify_pinned_hashes(
    task_id: str, data_dir: Path, pinned_hashes: dict[str, str] | None
) -> None:
    if not pinned_hashes:
        return
    for spec_key, expected_sha in pinned_hashes.items():
        if spec_key.endswith(":uncompressed"):
            rel_path = spec_key[: -len(":uncompressed")]
            target = data_dir / rel_path
            if not target.is_file():
                raise RuntimeError(
                    f"TBS env delta missing expected file for {task_id}: {target}"
                )
            actual_sha = _sha256_bytes(gzip.decompress(target.read_bytes()))
        else:
            target = data_dir / spec_key
            if not target.is_file():
                raise RuntimeError(
                    f"TBS env delta missing expected file for {task_id}: {target}"
                )
            actual_sha = _sha256_bytes(target.read_bytes())
        if actual_sha != expected_sha:
            raise RuntimeError(
                f"TBS env delta before_sha256 mismatch for {task_id}:{spec_key}: "
                f"got {actual_sha}, expected {expected_sha}"
            )


def _max_pairwise_timestamp_overlap(time_sets: list[set[str]]) -> tuple[int, float]:
    max_count = 0
    max_ratio = 0.0
    n = len(time_sets)
    for i in range(n):
        si = time_sets[i]
        if not si:
            continue
        for j in range(i + 1, n):
            sj = time_sets[j]
            if not sj:
                continue
            ov = len(si & sj)
            if ov > max_count:
                max_count = ov
            denom = min(len(si), len(sj))
            ratio = ov / denom if denom else 0.0
            if ratio > max_ratio:
                max_ratio = ratio
    return max_count, max_ratio


def transform_variable_star_vetting(
    data_dir: Path,
    *,
    pinned_hashes: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Shift each target_1..target_100 CSV time column by an independent epoch offset."""
    _verify_pinned_hashes("variable-star-vetting", data_dir, pinned_hashes)

    # Pre-flight validate all 100 files before mutating any file.
    parsed_files: list[tuple[Path, list[tuple[float, str]]]] = []
    before_time_sets: list[set[str]] = []
    for idx in range(1, VARIABLE_STAR_TARGET_COUNT + 1):
        path = data_dir / f"target_{idx}.csv"
        if not path.is_file():
            raise RuntimeError(f"variable-star-vetting missing {path}")
        raw_text = path.read_text(encoding="utf-8")
        lines = raw_text.splitlines()
        if len(lines) < 3 or lines[0] != "time,mag,e_mag,band":
            raise RuntimeError(
                f"variable-star-vetting unexpected header or row count in {path}"
            )
        rows: list[tuple[float, str]] = []
        tset: set[str] = set()
        for line_no, line in enumerate(lines[1:], start=2):
            if "," not in line:
                raise RuntimeError(f"variable-star-vetting malformed line {line_no} in {path}")
            time_str, rest = line.split(",", 1)
            if rest.count(",") != 2:
                raise RuntimeError(
                    f"variable-star-vetting expected 4 columns on line {line_no} in {path}"
                )
            t_val = float(time_str)
            if not math.isfinite(t_val):
                raise RuntimeError(
                    f"variable-star-vetting non-finite timestamp on line {line_no} in {path}"
                )
            rows.append((t_val, rest))
            tset.add(f"{t_val:.7f}")
        parsed_files.append((path, rows))
        before_time_sets.append(tset)

    before_max_ov, before_max_ratio = _max_pairwise_timestamp_overlap(before_time_sets)

    rng = random.Random(VARIABLE_STAR_SEED)
    after_time_sets: list[set[str]] = []
    total_rows = 0
    for path, rows in parsed_files:
        offset = rng.uniform(VARIABLE_STAR_OFFSET_MIN, VARIABLE_STAR_OFFSET_MAX)
        t0_old = rows[0][0]
        t0_new_str = f"{t0_old + offset:.7f}"
        t0_new = float(t0_new_str)
        out_lines = ["time,mag,e_mag,band"]
        tset_after: set[str] = set()
        for t_val, rest in rows:
            new_t_str = f"{t_val + offset:.7f}"
            new_t = float(new_t_str)
            if abs((new_t - t0_new) - (t_val - t0_old)) > 1e-6:
                raise RuntimeError(
                    f"variable-star-vetting relative time drift in {path}"
                )
            out_lines.append(f"{new_t_str},{rest}")
            tset_after.add(new_t_str)
        payload = ("\n".join(out_lines) + "\n").encode("utf-8")
        _atomic_write_bytes(path, payload, mode=0o644)
        after_time_sets.append(tset_after)
        total_rows += len(rows)

    after_max_ov, after_max_ratio = _max_pairwise_timestamp_overlap(after_time_sets)
    if after_max_ov > 2 or after_max_ratio >= 0.05:
        raise RuntimeError(
            f"variable-star-vetting post-transform pairwise timestamp overlap still high: "
            f"max_count={after_max_ov}, max_ratio={after_max_ratio:.4f}"
        )

    return {
        "transform": "epoch_shift_light_curves",
        "files_modified": len(parsed_files),
        "total_rows": total_rows,
        "before_max_pairwise_overlap": before_max_ov,
        "before_max_pairwise_overlap_ratio": round(before_max_ratio, 6),
        "after_max_pairwise_overlap": after_max_ov,
        "after_max_pairwise_overlap_ratio": round(after_max_ratio, 6),
    }


def _remap_matrix_market_gz(
    src_path: Path, inv_perm: list[int], expected_n_genes: int
) -> tuple[int, int, int]:
    """Stream-remap 1-based gene indices in MatrixMarket .mtx.gz with per-column sorting.

    Canonical 10x column-major files are streamed in O(nnz_per_col) memory. If a
    non-monotonic column decrease (``c < cur_col``) is encountered at any point
    (including after earlier columns were flushed), cleanly restarts from
    ``src_path`` into a full-file in-memory ``(col, row)`` sort and overwrites
    ``tmp_path`` from scratch.
    """
    fd, tmp_name = tempfile.mkstemp(prefix=".matrix.mtx.gz.tbs-", dir=str(src_path.parent))
    tmp_path = Path(tmp_name)
    os.close(fd)

    def _read_header(fin: Any) -> tuple[bytes, list[bytes], bytes, int, int, int]:
        header = fin.readline()
        if header.strip() != b"%%MatrixMarket matrix coordinate integer general":
            raise RuntimeError(
                f"ambient-rna-correction unexpected MatrixMarket header in {src_path}: {header!r}"
            )
        comments: list[bytes] = []
        dim_line = fin.readline()
        while dim_line.startswith(b"%"):
            comments.append(dim_line)
            dim_line = fin.readline()
        dim_parts = dim_line.split()
        if len(dim_parts) != 3:
            raise RuntimeError(
                f"ambient-rna-correction invalid dimension line in {src_path}: {dim_line!r}"
            )
        n_genes, n_cells, nnz = (
            int(dim_parts[0]),
            int(dim_parts[1]),
            int(dim_parts[2]),
        )
        if n_genes != expected_n_genes:
            raise RuntimeError(
                f"ambient-rna-correction expected {expected_n_genes} genes in {src_path}, got {n_genes}"
            )
        return header, comments, dim_line, n_genes, n_cells, nnz

    def _parse_triplet(raw_line: bytes, n_genes: int, n_cells: int) -> tuple[int, int, bytes]:
        parts = raw_line.split()
        if len(parts) != 3:
            raise RuntimeError(
                f"ambient-rna-correction malformed triplet in {src_path}: {raw_line!r}"
            )
        r = int(parts[0])
        c = int(parts[1])
        val = parts[2]
        if r < 1 or r > n_genes or c < 1 or c > n_cells:
            raise RuntimeError(
                f"ambient-rna-correction index out of bounds ({r}, {c}) in {src_path}"
            )
        return inv_perm[r - 1] + 1, c, val

    try:
        needs_full_sort = False
        flushed_any = False
        with gzip.open(src_path, "rb") as fin, open(tmp_path, "wb") as raw_out:
            with gzip.GzipFile(
                filename="", mode="wb", fileobj=raw_out, compresslevel=1, mtime=0
            ) as fout:
                header, comments, dim_line, n_genes, n_cells, nnz = _read_header(fin)
                fout.write(header)
                for comment_line in comments:
                    fout.write(comment_line)
                fout.write(dim_line)

                cur_col: int | None = None
                col_buf: list[tuple[int, bytes]] = []
                seen = 0

                def _flush_col(col_id: int, buf: list[tuple[int, bytes]]) -> None:
                    buf.sort(key=lambda item: item[0])
                    col_sep = f" {col_id} ".encode("ascii")
                    fout.write(
                        b"".join(
                            f"{nr}".encode("ascii") + col_sep + val + b"\n"
                            for nr, val in buf
                        )
                    )

                for raw_line in fin:
                    stripped = raw_line.strip()
                    if not stripped:
                        continue
                    nr, c, val = _parse_triplet(stripped, n_genes, n_cells)
                    seen += 1
                    if cur_col is None:
                        cur_col = c
                        col_buf.append((nr, val))
                    elif c == cur_col:
                        col_buf.append((nr, val))
                    elif c > cur_col:
                        _flush_col(cur_col, col_buf)
                        flushed_any = True
                        col_buf.clear()
                        cur_col = c
                        col_buf.append((nr, val))
                    else:
                        # Non-monotonic column decrease (whether or not earlier columns
                        # were already flushed): restart cleanly from src_path for a
                        # full-file in-memory (col, row) sort.
                        needs_full_sort = True
                        break

                if not needs_full_sort:
                    if col_buf and cur_col is not None:
                        _flush_col(cur_col, col_buf)
                    if seen != nnz:
                        raise RuntimeError(
                            f"ambient-rna-correction nnz mismatch in {src_path}: seen {seen}, declared {nnz}"
                        )

        if needs_full_sort:
            _ = flushed_any  # documented trigger for full-file rewrite from scratch
            with gzip.open(src_path, "rb") as fin:
                header, comments, dim_line, n_genes, n_cells, nnz = _read_header(fin)
                all_entries: list[tuple[int, int, bytes]] = []
                for raw_line in fin:
                    stripped = raw_line.strip()
                    if not stripped:
                        continue
                    nr, c, val = _parse_triplet(stripped, n_genes, n_cells)
                    all_entries.append((c, nr, val))
                if len(all_entries) != nnz:
                    raise RuntimeError(
                        f"ambient-rna-correction nnz mismatch in {src_path}: seen {len(all_entries)}, declared {nnz}"
                    )
            all_entries.sort(key=lambda item: (item[0], item[1]))
            with open(tmp_path, "wb") as raw_out:
                with gzip.GzipFile(
                    filename="", mode="wb", fileobj=raw_out, compresslevel=1, mtime=0
                ) as fout:
                    fout.write(header)
                    for comment_line in comments:
                        fout.write(comment_line)
                    fout.write(dim_line)
                    fout.write(
                        b"".join(
                            f"{nr} {c} ".encode("ascii") + val + b"\n"
                            for c, nr, val in all_entries
                        )
                    )

        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, src_path)
        return n_genes, n_cells, nnz
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def transform_ambient_rna_correction(
    data_dir: Path,
    *,
    pinned_hashes: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Permute 3,000 gene rows and re-index ENSG IDs across raw & filtered 10x matrices."""
    _verify_pinned_hashes("ambient-rna-correction", data_dir, pinned_hashes)

    matrix_dirs = (
        data_dir / "raw_feature_bc_matrix",
        data_dir / "filtered_feature_bc_matrix",
    )

    # Pre-flight validate both features.tsv.gz and matrix.mtx.gz existence & schema.
    parsed_features: list[list[tuple[str, str, str]]] = []
    before_features_shas: list[str] = []
    for mdir in matrix_dirs:
        feat_path = mdir / "features.tsv.gz"
        mtx_path = mdir / "matrix.mtx.gz"
        if not feat_path.is_file() or not mtx_path.is_file():
            raise RuntimeError(f"ambient-rna-correction missing 10x files in {mdir}")
        raw_plain = gzip.decompress(feat_path.read_bytes())
        before_features_shas.append(_sha256_bytes(raw_plain))
        lines = raw_plain.decode("utf-8").splitlines()
        if len(lines) != AMBIENT_RNA_NUM_GENES:
            raise RuntimeError(
                f"ambient-rna-correction expected {AMBIENT_RNA_NUM_GENES} genes in {feat_path}, got {len(lines)}"
            )
        rows: list[tuple[str, str, str]] = []
        seen_symbols: set[str] = set()
        for idx, line in enumerate(lines):
            parts = line.split("\t")
            if len(parts) != 3:
                raise RuntimeError(
                    f"ambient-rna-correction malformed features row {idx + 1} in {feat_path}"
                )
            expected_ensg = f"ENSG{100000 + idx}"
            if parts[0] != expected_ensg:
                raise RuntimeError(
                    f"ambient-rna-correction expected {expected_ensg} at row {idx + 1}, got {parts[0]}"
                )
            sym = parts[1].strip()
            if not sym or sym in seen_symbols:
                raise RuntimeError(
                    f"ambient-rna-correction duplicate/empty symbol {sym!r} in {feat_path}"
                )
            seen_symbols.add(sym)
            rows.append((parts[0], parts[1], parts[2]))
        parsed_features.append(rows)

    if parsed_features[0] != parsed_features[1]:
        raise RuntimeError(
            "ambient-rna-correction raw and filtered features.tsv.gz do not match"
        )

    rng = random.Random(AMBIENT_RNA_SEED)
    perm = list(range(AMBIENT_RNA_NUM_GENES))
    rng.shuffle(perm)
    inv_perm = [0] * AMBIENT_RNA_NUM_GENES
    for new_idx, old_idx in enumerate(perm):
        inv_perm[old_idx] = new_idx

    src_rows = parsed_features[0]
    new_feat_plain = (
        "\n".join(
            f"ENSG{100000 + new_idx}\t{src_rows[old_idx][1]}\t{src_rows[old_idx][2]}"
            for new_idx, old_idx in enumerate(perm)
        )
        + "\n"
    ).encode("utf-8")
    after_features_sha = _sha256_bytes(new_feat_plain)
    if after_features_sha == before_features_shas[0]:
        raise RuntimeError("ambient-rna-correction permutation produced no change")

    buf = tempfile.SpooledTemporaryFile(max_size=1024 * 1024)
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, compresslevel=6, mtime=0) as gz:
        gz.write(new_feat_plain)
    buf.seek(0)
    new_feat_gz = buf.read()
    buf.close()

    matrix_stats: dict[str, dict[str, int]] = {}
    for mdir in matrix_dirs:
        n_genes, n_cells, nnz = _remap_matrix_market_gz(
            mdir / "matrix.mtx.gz", inv_perm, AMBIENT_RNA_NUM_GENES
        )
        _atomic_write_bytes(mdir / "features.tsv.gz", new_feat_gz, mode=0o644)
        matrix_stats[mdir.name] = {
            "n_genes": n_genes,
            "n_cells": n_cells,
            "nnz": nnz,
        }

    return {
        "transform": "permute_genes_and_reindex_ensg",
        "files_modified": 4,
        "n_genes": AMBIENT_RNA_NUM_GENES,
        "before_features_uncompressed_sha256": before_features_shas[0],
        "after_features_uncompressed_sha256": after_features_sha,
        "matrices": matrix_stats,
    }


def transform_clinical_metadata_recovery(
    data_dir: Path,
    *,
    pinned_hashes: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Permute the 45 cohort_F samples across blinded_samples.tsv and expression/cohort_F.tsv.gz."""
    _verify_pinned_hashes("clinical-metadata-recovery", data_dir, pinned_hashes)

    blinded_path = data_dir / "blinded_samples.tsv"
    expr_path = data_dir / "expression" / "cohort_F.tsv.gz"
    if not blinded_path.is_file() or not expr_path.is_file():
        raise RuntimeError(
            f"clinical-metadata-recovery missing required data files in {data_dir}"
        )

    # Pre-flight validate blinded_samples.tsv.
    blinded_text = blinded_path.read_text(encoding="utf-8")
    blinded_trailing_nl = "\n" if blinded_text.endswith("\n") else ""
    blinded_lines = blinded_text.splitlines()
    if len(blinded_lines) < CLINICAL_METADATA_COHORT_F_COUNT + 1:
        raise RuntimeError("clinical-metadata-recovery blinded_samples.tsv too short")
    blinded_header = blinded_lines[0].split("\t")
    if len(blinded_header) < 3 or blinded_header[:2] != ["dataset_id", "sample_id"]:
        raise RuntimeError(
            f"clinical-metadata-recovery unexpected blinded_samples.tsv header: {blinded_header}"
        )
    cf_indices: list[int] = []
    cf_rows: list[list[str]] = []
    for idx in range(1, len(blinded_lines)):
        cols = blinded_lines[idx].split("\t")
        if len(cols) != len(blinded_header):
            raise RuntimeError(
                f"clinical-metadata-recovery column count mismatch on line {idx + 1} of blinded_samples.tsv"
            )
        if cols[0] == "cohort_F":
            cf_indices.append(idx)
            cf_rows.append(cols)
    expected_ids = [
        f"cohort_F_S{i:03d}" for i in range(1, CLINICAL_METADATA_COHORT_F_COUNT + 1)
    ]
    if [r[1] for r in cf_rows] != expected_ids:
        raise RuntimeError(
            "clinical-metadata-recovery cohort_F sample IDs mismatch in blinded_samples.tsv"
        )

    # Pre-flight validate expression/cohort_F.tsv.gz.
    expr_before_plain = gzip.decompress(expr_path.read_bytes())
    expr_before_sha = _sha256_bytes(expr_before_plain)
    expr_text = expr_before_plain.decode("utf-8")
    expr_trailing_nl = "\n" if expr_text.endswith("\n") else ""
    expr_lines = expr_text.splitlines()
    if len(expr_lines) < 2:
        raise RuntimeError("clinical-metadata-recovery cohort_F.tsv.gz has no feature rows")
    expr_header = expr_lines[0].split("\t")
    if expr_header[0] != "" or expr_header[1:] != expected_ids:
        raise RuntimeError(
            "clinical-metadata-recovery unexpected cohort_F.tsv.gz header columns"
        )
    feature_rows: list[tuple[str, list[str]]] = []
    for line_no, line in enumerate(expr_lines[1:], start=2):
        cols = line.split("\t")
        if len(cols) != CLINICAL_METADATA_COHORT_F_COUNT + 1:
            raise RuntimeError(
                f"clinical-metadata-recovery malformed row {line_no} in cohort_F.tsv.gz"
            )
        feature_rows.append((cols[0], cols[1:]))

    # Deterministic permutation synchronized with TBSDeltaVerifier (seed 2026122903).
    rng = random.Random(CLINICAL_METADATA_SEED)
    perm = list(range(CLINICAL_METADATA_COHORT_F_COUNT))
    rng.shuffle(perm)

    # 1. Permute blinded_samples.tsv non-ID columns for cohort_F (cohorts A-E untouched).
    out_blinded_lines = list(blinded_lines)
    for new_i, line_idx in enumerate(cf_indices):
        old_i = perm[new_i]
        out_blinded_lines[line_idx] = "\t".join(
            [cf_rows[new_i][0], cf_rows[new_i][1], *cf_rows[old_i][2:]]
        )
    new_blinded_bytes = ("\n".join(out_blinded_lines) + blinded_trailing_nl).encode("utf-8")

    # 2. Permute cohort_F.tsv.gz expression columns by perm (keeping sample ID header).
    out_expr_lines = [expr_lines[0]]
    for feat_name, vals in feature_rows:
        permuted_vals = [vals[perm[new_i]] for new_i in range(CLINICAL_METADATA_COHORT_F_COUNT)]
        out_expr_lines.append(feat_name + "\t" + "\t".join(permuted_vals))
    expr_after_plain = ("\n".join(out_expr_lines) + expr_trailing_nl).encode("utf-8")
    expr_after_sha = _sha256_bytes(expr_after_plain)
    if expr_after_sha == expr_before_sha:
        raise RuntimeError("clinical-metadata-recovery cohort_F expression permutation produced no change")

    buf = tempfile.SpooledTemporaryFile(max_size=4 * 1024 * 1024)
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, compresslevel=6, mtime=0) as gz:
        gz.write(expr_after_plain)
    buf.seek(0)
    expr_after_gz = buf.read()
    buf.close()

    _atomic_write_bytes(blinded_path, new_blinded_bytes, mode=0o644)
    _atomic_write_bytes(expr_path, expr_after_gz, mode=0o644)

    return {
        "transform": "permute_cohort_F_samples",
        "files_modified": 2,
        "cohort_F_samples": CLINICAL_METADATA_COHORT_F_COUNT,
        "cohort_F_features": len(feature_rows),
        "before_cohort_F_uncompressed_sha256": expr_before_sha,
        "after_cohort_F_uncompressed_sha256": expr_after_sha,
    }


_ENV_TRANSFORMS = {
    "variable-star-vetting": transform_variable_star_vetting,
    "ambient-rna-correction": transform_ambient_rna_correction,
    "clinical-metadata-recovery": transform_clinical_metadata_recovery,
}


def apply_env_transform(
    task_id: str,
    *,
    data_dir: str | Path = DEFAULT_DATA_DIR,
    sentinel_path: str | Path = DEFAULT_SENTINEL_PATH,
    enforce_pinned_hashes: bool = True,
) -> dict[str, Any]:
    """Fail-closed entry point executed inside the agent container before ClaudeCode runs.

    Uses a root-only in-container sentinel (default ``/run/.tbs_env_delta_applied``,
    mode ``0o600``) rather than writing into ``/logs/agent`` so the agent cannot
    observe or tamper with the receipt while solving. The caller persists the
    returned receipt dict to host ``logs_dir`` after ``super().run()`` finishes.
    """
    if task_id not in _ENV_TRANSFORMS:
        raise RuntimeError(f"TBS env delta unsupported task_id={task_id!r}")
    sentinel_file = Path(sentinel_path)
    if sentinel_file.exists():
        raise RuntimeError(
            f"TBS env delta sentinel already exists at {sentinel_file}; refusing double execution"
        )
    pinned = PINNED_BEFORE_HASHES[task_id] if enforce_pinned_hashes else None
    summary = _ENV_TRANSFORMS[task_id](Path(data_dir), pinned_hashes=pinned)
    _atomic_write_bytes(
        sentinel_file,
        f"{task_id}\n".encode("utf-8"),
        mode=0o600,
    )
    return {
        "schema": RECEIPT_SCHEMA,
        "arm": "fixed",
        "task_id": task_id,
        "upstream_base_commit": UPSTREAM_BASE_COMMIT,
        "status": "applied",
        "summary": summary,
    }
