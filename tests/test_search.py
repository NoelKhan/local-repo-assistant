from local_repo_assistant.search import BM25, cosine, fuse, rank, stem, tokenize


def test_tokenize_splits_identifiers_and_drops_stopwords():
    toks = tokenize("How does parseConfigFile handle MAX_RETRIES?")
    assert "parseconfigfile" in toks and "pars" in toks and "config" in toks and "file" in toks
    assert "max_retries" in toks and "retri" not in toks and "max" in toks
    assert "how" not in toks and "does" not in toks


def test_stem_is_conservative():
    assert stem("retries") == "retry"
    assert stem("running") == "runn"
    assert stem("rotate") == stem("rotating") == stem("rotated")
    assert stem("class") == "class"
    assert stem("pins") == "pin"


def test_bm25_prefers_rare_matching_terms():
    docs = [
        tokenize("the vent opens above the threshold"),
        tokenize("the pump waters the soil"),
        tokenize("generic text about the greenhouse and the vent"),
    ]
    scores = BM25(docs).scores(tokenize("when does the vent open"))
    assert rank(scores)[0] == 0
    assert scores[1] == 0


def test_rank_drops_zero_scores():
    assert rank([0.0, 2.0, 1.0, 0.0]) == [1, 2]


def test_cosine():
    assert cosine([1, 0], [1, 0]) == 1.0
    assert cosine([1, 0], [0, 1]) == 0.0
    assert cosine([0, 0], [1, 1]) == 0.0


def test_fuse_rewards_agreement():
    fused = fuse([[3, 1, 2], [1, 3, 0]])
    assert [i for i, _ in fused][:2] in ([1, 3], [3, 1])
    assert dict(fused)[0] < dict(fused)[1]
