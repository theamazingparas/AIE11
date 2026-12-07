"""Unit tests for retrieval_app/corpus.py.

Run from the `Week 1` folder:

    uv run pytest -v

Each test is a table of cases: read a row as "given these inputs,
expect this". To add a case, add a row.
"""

import math
from pathlib import Path

import pytest

from retrieval_app.corpus import load_corpus, split_corpus

SHIPPED_GUIDE = Path(__file__).resolve().parent.parent / "data" / "HealthWellnessGuide.txt"


def sample_text(n: int) -> str:
    """A deterministic string of exactly n characters."""
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789"
    return "".join(alphabet[i % len(alphabet)] for i in range(n))


# =============================================================================
# load_corpus
# =============================================================================


@pytest.mark.parametrize(
    "content",
    [
        pytest.param("line one\nline two\n", id="multi-line"),
        pytest.param("", id="empty-file"),
        pytest.param("café — naïve résumé 🧘", id="non-ascii-utf8"),
    ],
)
@pytest.mark.parametrize("as_type", [Path, str], ids=["Path", "str"])
def test_load_corpus_returns_file_contents(tmp_path, content, as_type):
    file = tmp_path / "corpus.txt"
    file.write_text(content, encoding="utf-8")

    assert load_corpus(as_type(file)) == content


def test_load_corpus_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_corpus(tmp_path / "does_not_exist.txt")


def test_load_corpus_shipped_guide_length():
    assert len(load_corpus(SHIPPED_GUIDE)) == 16_206


# =============================================================================
# split_corpus: exact outputs on tiny inputs you can check by eye
# =============================================================================


@pytest.mark.parametrize(
    "text, chunk_size, chunk_overlap, expected",
    [
        pytest.param("", 10, 2, [], id="empty-text"),
        pytest.param("x", 10, 2, ["x"], id="single-char"),
        pytest.param("short text", 1000, 200, ["short text"], id="shorter-than-chunk"),
        pytest.param("abc", 1, 0, ["a", "b", "c"], id="chunk-size-1"),
        pytest.param("abcdef", 3, 0, ["abc", "def"], id="no-overlap-even"),
        pytest.param("abcdefg", 3, 0, ["abc", "def", "g"], id="no-overlap-short-tail"),
        pytest.param("abcdefg", 3, 1, ["abc", "cde", "efg", "g"], id="overlap-1"),
        pytest.param("abcde", 5, 1, ["abcde", "e"], id="exactly-chunk-size"),
        pytest.param("🧘🧘🧘🧘🧘", 2, 0, ["🧘🧘", "🧘🧘", "🧘"], id="counts-chars-not-bytes"),
    ],
)
def test_split_corpus_exact_output(text, chunk_size, chunk_overlap, expected):
    assert split_corpus(text, chunk_size, chunk_overlap) == expected


# =============================================================================
# split_corpus: properties that must hold for any text and settings
# =============================================================================

# (text length, chunk_size, chunk_overlap)
CONFIGS = [
    pytest.param(1000, 100, 20, id="N=1000,size=100,overlap=20"),
    pytest.param(999, 100, 20, id="N=999,size=100,overlap=20"),
    pytest.param(1001, 100, 20, id="N=1001,size=100,overlap=20"),
    pytest.param(5000, 1000, 200, id="N=5000,defaults"),
    pytest.param(95, 10, 0, id="N=95,no-overlap"),
    pytest.param(7, 3, 1, id="N=7,tiny"),
]


@pytest.mark.parametrize("n, chunk_size, chunk_overlap", CONFIGS)
def test_chunk_count_matches_ceil_formula(n, chunk_size, chunk_overlap):
    chunks = split_corpus(sample_text(n), chunk_size, chunk_overlap)

    assert len(chunks) == math.ceil(n / (chunk_size - chunk_overlap))


@pytest.mark.parametrize("n, chunk_size, chunk_overlap", CONFIGS)
def test_no_chunk_exceeds_chunk_size(n, chunk_size, chunk_overlap):
    chunks = split_corpus(sample_text(n), chunk_size, chunk_overlap)

    assert all(len(chunk) <= chunk_size for chunk in chunks)


@pytest.mark.parametrize("n, chunk_size, chunk_overlap", CONFIGS)
def test_first_chunk_is_start_of_text(n, chunk_size, chunk_overlap):
    text = sample_text(n)

    assert split_corpus(text, chunk_size, chunk_overlap)[0] == text[:chunk_size]


@pytest.mark.parametrize("n, chunk_size, chunk_overlap", CONFIGS)
def test_consecutive_chunks_share_overlap(n, chunk_size, chunk_overlap):
    chunks = split_corpus(sample_text(n), chunk_size, chunk_overlap)
    full_chunk_pairs = [(a, b) for a, b in zip(chunks, chunks[1:]) if len(a) == chunk_size]

    for prev, nxt in full_chunk_pairs:
        assert prev[chunk_size - chunk_overlap:] == nxt[:chunk_overlap]


@pytest.mark.parametrize("n, chunk_size, chunk_overlap", CONFIGS)
def test_no_text_is_lost(n, chunk_size, chunk_overlap):
    # Each chunk contributes its first `step` characters exactly once.
    text = sample_text(n)
    step = chunk_size - chunk_overlap
    chunks = split_corpus(text, chunk_size, chunk_overlap)

    assert "".join(chunk[:step] for chunk in chunks) == text


def test_shipped_guide_gives_21_chunks_on_defaults():
    assert len(split_corpus(load_corpus(SHIPPED_GUIDE))) == 21


# =============================================================================
# split_corpus: invalid settings
# =============================================================================
# The docstring doesn't say what should happen here. These cases encode one
# reasonable choice: refuse loudly rather than return a silently wrong result.
# Decide for yourself whether you agree.


@pytest.mark.parametrize(
    "chunk_size, chunk_overlap",
    [
        pytest.param(10, 10, id="overlap-equals-size (step 0: loop never advances)"),
        pytest.param(10, 20, id="overlap-exceeds-size (step < 0: range() yields nothing)"),
    ],
)
def test_invalid_overlap_raises(chunk_size, chunk_overlap):
    with pytest.raises(ValueError):
        split_corpus(sample_text(100), chunk_size, chunk_overlap)
