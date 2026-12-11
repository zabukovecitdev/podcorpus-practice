from podcorpus.text import normalize


def test_normalize():
    assert normalize("Well, I DON'T know!  Mm-hmm.") == "well i don't know mm hmm"
