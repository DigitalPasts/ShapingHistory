"""Hard-coded unit tests for the helpers (run: pytest shape_topics/tests). Data-level checks live inside each step
(_cfg.check) and stop the pipeline when they fail."""
import os, sys, numpy as np, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from _cfg import bl_model, VAE, GEOM
from _domains import DOMAINS, lad_domain, clean_gloss, LAD, LEX, HYP

def test_atf_words():
    from _atf import words
    assert words('1(gesz2) 3(u) gurusz u4 1(disz)-sze3') == ['1(geš₂)', '3(u)', 'guruš', 'u₄', '1(diš)-še₃']
    assert words('_ku3-babbar_ i-s,a-ab-ba-tu#') == ['KU₃.BABBAR', 'i-ṣa-ab-ba-tu']
    assert words('a-na {d}utu-ha-s,i-ir [qi2]-bi2-ma') == ['a-na', '{d}utu-ha-ṣi-ir', 'qi₂-bi₂-ma']
    assert words('[...] x') == ['x', 'x']
    assert 'd' in words('{d utu')          # unbalanced braces are dropped, not crashing BabyLemmatizer

def test_date_lines():
    from _atf import is_date_line, words
    assert is_date_line(words('mu si-mu-ru-um{ki} ba-hul'))
    assert is_date_line(words('iti sze-sag11-ku5'))
    assert not is_date_line(words('ki szesz-kal-la-ta'))

def test_routing():
    assert bl_model('Ur III', 'sux', 'Administrative') == 'sumerian-adm'
    assert bl_model('Old Babylonian', 'sux', 'Literary') == 'sumerian-lit'
    assert bl_model('Old Babylonian', 'akk', 'Letter') == 'babylonian-2nd'
    assert bl_model('Neo-Assyrian', 'akk', 'Letter') == 'neo-assyrian'
    assert bl_model('Middle Assyrian', 'akk', 'Legal') == 'middle-assyrian'
    assert bl_model('Achaemenid', 'akk', 'Administrative') == 'babylonian-1st'
    assert bl_model('Uruk III', 'qpc', 'Administrative') is None
    assert bl_model(float('nan'), float('nan'), 'unknown') == 'babylonian-2nd'

def test_domain_tables():
    assert len(set(DOMAINS)) == len(DOMAINS)
    assert all(d in DOMAINS for _, d in LAD) and all(d in DOMAINS for _, d in HYP)
    assert all(d in DOMAINS for d in LEX.values())
    assert lad_domain('birds; animals; ') == 'animals' and lad_domain('textiles; ') == 'textiles' and lad_domain('') is None
    assert clean_gloss('to go (away); come') == 'go'

def test_wordnet_domain():
    pytest.importorskip('nltk')
    from _domains import wordnet_domain
    try: d = wordnet_domain('sheep', 'N')[0]
    except LookupError: pytest.skip('WordNet data not installed')
    assert d == 'animals'
    assert wordnet_domain('barley', 'N')[0] == 'cereals'
    assert wordnet_domain('receive', 'V')[0] == 'transfer_possession'

def test_residualize_and_z():
    from _design import residualize, robust_z
    rng = np.random.default_rng(0); C = rng.normal(size=(500, 3)); Y = C @ [1., 2., -1.] + rng.normal(size=500) * .1
    R = residualize(Y[:, None], C); assert abs(np.corrcoef(R[:, 0], C[:, 0])[0, 1]) < 1e-8
    Z = robust_z(np.r_[np.zeros(50), 100.][:, None] + rng.normal(size=(51, 1)))
    assert Z.max() <= 5 and Z.min() >= -5

def test_feature_lists():
    assert len(VAE) == 12 and len(GEOM) == 12
