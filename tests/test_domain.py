import pytest

from scrobblescope.domain import (
    COVER_WASH_COUNT,
    cover_wash_index,
    format_album_key,
    normalize_name,
    normalize_track_name,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(
            "Everything In Its Right Place (Live)",
            "everything in its right place live",
            id="parentheses",
        ),
        pytest.param(
            "\u30e1\u30ae\u30c4\u30cd",
            "\u30e1\u30ae\u30c4\u30cd",
            id="japanese_katakana",
        ),
        pytest.param(
            "\u0421\u043e\u043f\u0440\u0430\u043d\u043e",
            "\u0441\u043e\u043f\u0440\u0430\u043d\u043e",
            id="cyrillic",
        ),
        pytest.param("Tom & Jerry", "tom jerry", id="ampersand"),
    ],
)
def test_normalize_track_name(raw, expected):
    """
    GIVEN a track title with ASCII punctuation, Japanese katakana, Cyrillic, or an ampersand
    WHEN normalize_track_name normalizes it
    THEN punctuation becomes space-collapsed lowercase while non-Latin characters stay intact.
    """
    assert normalize_track_name(raw) == expected


def test_normalize_name_ep_preserved_in_artist_stripped_from_album():
    """
    GIVEN an artist literally named 'EP' and an album literally titled 'EP'
    WHEN normalize_name is called
    THEN the artist key retains 'ep' and the album, which would strip to
    nothing, keys on its own text instead of collapsing to ''.
    """
    artist, album = normalize_name("EP", "EP")
    assert artist == "ep"
    assert album == "ep"


def test_normalize_name_empty_remainder_keeps_distinct_pipe_free_identity():
    """
    GIVEN titles that normalize to nothing ('?', '!', 'EP', '||')
    WHEN normalize_name is called for one artist
    THEN each album half is non-empty, different titles get different keys,
    and no half contains the wire separator '|'.
    """
    keys = {t: normalize_name("bassvictim", t) for t in ("?", "!", "EP", "||")}
    assert all(album for _, album in keys.values())
    assert len({album for _, album in keys.values()}) == len(keys)
    assert all("|" not in half for key in keys.values() for half in key)
    assert normalize_name("a", "||")[1] == "^^"


@pytest.mark.parametrize(
    ("artist", "album"),
    [
        ("Radiohead", "OK Computer (Deluxe Edition)"),
        ("Bass", "Basspunk 2"),
        ("宇多田ヒカル", "初恋"),
        ("New Edition", "Heart Break"),
        ("New Edition", "Collector's Edition"),
        ("Artist", "|"),
        ("Artist", "EP |"),
        ("Artist", "||"),
        ("Artist", "?"),
        ("Artist", "EP"),
        ("Artist", "!!!"),
    ],
)
def test_normalize_name_is_idempotent(artist, album):
    """
    GIVEN any artist and album
    WHEN the normalized key is normalized again
    THEN it comes back unchanged, because both provider searches re-normalize
    the key they are given and a key that drifts can never match.
    """
    key = normalize_name(artist, album)
    assert normalize_name(*key) == key


@pytest.mark.parametrize(
    ("artist", "album", "expected"),
    [
        ("Radiohead", "OK Computer (Deluxe Edition)", ("radiohead", "ok computer")),
        ("Bass", "Basspunk 2", ("bass", "basspunk 2")),
        ("宇多田ヒカル", "初恋", ("宇多田ヒカル", "初恋")),
        ("New Edition", "Heart Break", ("new edition", "heart break")),
        ("The Beatles.", "Let It Be (Deluxe Edition)", ("the beatles", "let it be")),
        (
            "Pink Floyd",
            "Wish You Were Here (Remastered)",
            ("pink floyd", "wish you were here"),
        ),
        ("Björk", "Debut", ("björk", "debut")),
        ("Sigur Rós", "Ágætis Byrjun", ("sigur rós", "ágætis byrjun")),
        ("New Edition", "Collector's Edition", ("new edition", "collector s")),
    ],
)
def test_normalize_name_nonempty_remainder_keys_unchanged(artist, album, expected):
    """
    GIVEN an artist and album with punctuation, metadata tags, or non-ASCII characters
    WHEN normalize_name computes the normalized pair
    THEN album metadata tags are stripped from the album only and characters normalize via NFKC.
    """
    assert normalize_name(artist, album) == expected


@pytest.mark.parametrize("album", ["?", "EP"])
def test_format_album_key_round_trips_empty_remainder_titles(album):
    """
    GIVEN an album whose title normalizes to nothing
    WHEN its key is formatted for the wire and split on '|'
    THEN the two halves come back unchanged.
    """
    key = normalize_name("gapyear", album)
    wire = format_album_key(key)
    assert wire.count("|") == 1
    assert tuple(wire.split("|")) == key


def test_normalize_name_no_collision_after_artist_fix():
    """
    GIVEN two artist/album pairs where both artist and album names are metadata words
    WHEN normalize_name is called on each
    THEN each artist retains its name and each empty-remainder album keeps its raw text.

    Asserting exact tuple equality prevents a false green from the album
    empty-remainder fallback keeping ('', 'tracks') != ('', 'edition') if
    clean(artist) ever stripped album metadata words again.
    """
    assert normalize_name("Bonus", "Tracks") == ("bonus", "tracks")
    assert normalize_name("Special", "Edition") == ("special", "edition")


def test_normalize_name_and_track_name_agree_on_non_latin():
    """
    GIVEN a non-Latin album and track name (Japanese katakana)
    WHEN normalize_name and normalize_track_name are both called
    THEN both produce non-empty output using the same NFKC code path.

    The previous mismatch -- normalize_name used NFKC (preserving non-Latin)
    while normalize_track_name used NFKD + encode('ascii', 'ignore') (stripping
    them) -- meant a Japanese album could be keyed correctly but every one of
    its tracks would normalize to '', causing playtime to be 0 and the album
    to be excluded by the min_tracks filter.
    """
    title = "\u30ae\u30df\u30c1\u30e7\u30b3\uff01\uff01"
    expected = "\u30ae\u30df\u30c1\u30e7\u30b3"

    _, album_key = normalize_name("BABYMETAL", title)
    track_key = normalize_track_name(title)

    assert album_key == track_key == expected, (
        "Non-Latin album and track names must survive normalization and agree; "
        "a mismatch means the NFKD+ascii-encode regression has been reintroduced."
    )


def test_cover_wash_index_is_pinned_across_processes():
    """
    GIVEN albums whose wash was computed once with zlib.crc32
    WHEN cover_wash_index is called now, in this process
    THEN each gets that same index, which Python's salted hash() could not
    promise: a wash that changed between requests would flicker on reload.

    Mutation: swap zlib.crc32 for hash() and these literals stop matching
    from the second interpreter on.
    """
    assert cover_wash_index("Radiohead", "OK Computer") == 7
    assert cover_wash_index("Artist A", "Album One") == 4
    assert cover_wash_index("Artist B", "Album Two") == 2


def test_cover_wash_index_is_stable_and_ignores_spelling_noise():
    """
    GIVEN one album spelled with different case, punctuation and edition tags
    WHEN cover_wash_index is called for each spelling
    THEN it returns one index, so the Results and Unmatched pages agree.

    Stability across calls and processes is guarded by the pinned-literals test above.
    """
    plain = cover_wash_index("the beatles", "let it be")
    assert plain == cover_wash_index("The Beatles.", "Let It Be (Deluxe Edition)")


def test_cover_wash_index_spreads_albums_over_every_wash():
    """
    GIVEN two hundred distinct albums
    WHEN cover_wash_index is called for each
    THEN every wash in range is used and none outside it, so a page of
    coverless rows is not one colour.
    """
    used = {cover_wash_index(f"Artist {n}", f"Album {n}") for n in range(200)}
    assert used == set(range(COVER_WASH_COUNT))


def test_cover_wash_index_accepts_missing_names():
    """
    GIVEN a row with no artist or album, or None for either
    WHEN cover_wash_index is called
    THEN it returns an in-range index rather than raising.
    """
    for artist, album in (("", ""), (None, None), ("Only Artist", None)):
        assert 0 <= cover_wash_index(artist, album) < COVER_WASH_COUNT
