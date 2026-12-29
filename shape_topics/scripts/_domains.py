"""Semantic domains for lemmas. One fixed list of 26 domains; each lemma gets ONE domain by the first rule that applies:
(1) Leipzig Akkadian Dictionary (LAD) domain of the entry (Akkadian only; LAD taxonomy, CC BY-NC-ND);
(2) WordNet 3.0 (Princeton) on the English guide word: hypernym checks first, then the lexicographer file (lexname);
(3) 'other'. The tables below ARE the method: edit them and rerun step 5."""
import re
DOMAINS = ['animals', 'cereals', 'food_drink', 'plants_wood', 'textiles', 'metals_stones', 'oils_substances', 'land_agriculture',
           'water_boats', 'buildings', 'objects_tools', 'military', 'people_occupations', 'kinship_household', 'trade_finance',
           'law', 'rulership_admin', 'cult_divinity', 'divination_astral', 'body_medicine', 'emotion_character',
           'speech_writing', 'time', 'measures_numbers', 'motion_travel', 'transfer_possession', 'making_work', 'other']
# LAD domain labels (lad_domain_taxonomy.xml terms) -> our domain; first match wins, so order matters
LAD = [('divination|omen|extispicy|astral|celestial', 'divination_astral'), ('divinity|cult|ritual|sacred|temple|materia magica', 'cult_divinity'),
       ('military|weapon', 'military'), ('judiciary|crime|punishment|sin, taboo', 'law'), ('rulership|government|institutions', 'rulership_admin'),
       ('trade|finance|debt|taxation', 'trade_finance'), ('kinship|household', 'kinship_household'),
       ('occupations|humans|demography|social status|age|artists|crafts', 'people_occupations'),
       ('birds|animals|mammals|fish|insects|reptiles|parts of animals', 'animals'), ('cereal|grain', 'cereals'),
       ('food|beer|beverages|consumption', 'food_drink'), ('plants|trees|wood', 'plants_wood'),
       ('textiles|garments|head-gear|cloth|ropes|leather', 'textiles'), ('metals|stones|minerals|jewelry', 'metals_stones'),
       ('oils|fats|materials|substances|liquids|earth|clay|colors', 'oils_substances'),
       ('agriculture|landscape|geographical|topographical|cosmic geography|hydraulic', 'land_agriculture'),
       ('watercraft|bodies of water|wetlands', 'water_boats'), ('buildings|building materials|furniture|interior', 'buildings'),
       ('containers|vessels|tools|nets|land vehicles|musical instruments|ornaments', 'objects_tools'),
       ('body parts|bodily|illness|disease|injury|medicine|birth|pregnancy|life and death', 'body_medicine'),
       ('emotion|character|physical appearance|need and desire', 'emotion_character'),
       ('articulation|communication|writing|sounds|music', 'speech_writing'),
       ('time|months|seasons|times of day', 'time'), ('numbers|metrology|mathematics|geometry|numerals', 'measures_numbers'),
       ('motion|travel|direction|location|cardinal', 'motion_travel')]
def lad_domain(s):
    s = (s or '').lower()
    for pat, d in LAD:
        if re.search(pat, s): return d
    return None
# WordNet hypernym synsets -> domain (checked along the hypernym closure of the first 2 noun senses)
HYP = [('deity.n.01', 'cult_divinity'), ('spiritual_being.n.01', 'cult_divinity'), ('cleric.n.01', 'cult_divinity'), ('religious_ritual.n.01', 'cult_divinity'),
       ('offering.n.02', 'cult_divinity'), ('temple.n.01', 'cult_divinity'),
       ('weapon.n.01', 'military'), ('soldier.n.01', 'military'), ('military_unit.n.01', 'military'), ('military_action.n.01', 'military'),
       ('ruler.n.01', 'rulership_admin'), ('official.n.01', 'rulership_admin'), ('administrator.n.01', 'rulership_admin'),
       ('relative.n.01', 'kinship_household'), ('spouse.n.01', 'kinship_household'),
       ('cereal.n.01', 'cereals'), ('grain.n.02', 'cereals'), ('flour.n.01', 'cereals'), ('bread.n.01', 'cereals'),
       ('livestock.n.01', 'animals'), ('animal.n.01', 'animals'),
       ('clothing.n.01', 'textiles'), ('fabric.n.01', 'textiles'), ('fiber.n.01', 'textiles'), ('cord.n.01', 'textiles'), ('leather.n.01', 'textiles'),
       ('metal.n.01', 'metals_stones'), ('gem.n.02', 'metals_stones'), ('jewelry.n.01', 'metals_stones'), ('stone.n.02', 'metals_stones'),
       ('container.n.01', 'objects_tools'), ('tool.n.01', 'objects_tools'), ('implement.n.01', 'objects_tools'), ('furniture.n.01', 'buildings'),
       ('vessel.n.02', 'water_boats'), ('body_of_water.n.01', 'water_boats'), ('waterway.n.01', 'water_boats'),
       ('building.n.01', 'buildings'), ('room.n.01', 'buildings'), ('structure.n.01', 'buildings'),
       ('vehicle.n.01', 'objects_tools'), ('device.n.01', 'objects_tools'),
       ('beverage.n.01', 'food_drink'), ('food.n.01', 'food_drink'), ('food.n.02', 'food_drink'),
       ('tree.n.01', 'plants_wood'), ('plant.n.02', 'plants_wood'), ('wood.n.01', 'plants_wood'),
       ('field.n.01', 'land_agriculture'), ('tract.n.01', 'land_agriculture'), ('agriculture.n.01', 'land_agriculture'),
       ('worker.n.01', 'people_occupations'), ('person.n.01', 'people_occupations'),
       ('document.n.01', 'speech_writing'), ('message.n.02', 'speech_writing'), ('writing.n.02', 'speech_writing'),
       ('law.n.01', 'law'), ('legal_document.n.01', 'law'), ('crime.n.01', 'law'), ('oath.n.01', 'law'),
       ('debt.n.01', 'trade_finance'), ('money.n.01', 'trade_finance'), ('payment.n.01', 'trade_finance'), ('tax.n.01', 'trade_finance'), ('price.n.02', 'trade_finance'),
       ('omen.n.01', 'divination_astral'), ('celestial_body.n.01', 'divination_astral'),
       ('body_part.n.01', 'body_medicine'), ('illness.n.01', 'body_medicine'), ('drug.n.01', 'body_medicine'),
       ('unit_of_measurement.n.01', 'measures_numbers'), ('number.n.02', 'measures_numbers'),
       ('time_period.n.01', 'time'), ('time_unit.n.01', 'time'), ('calendar_month.n.01', 'time')]
LEX = {'noun.animal': 'animals', 'noun.food': 'food_drink', 'noun.plant': 'plants_wood', 'noun.substance': 'oils_substances',
       'noun.body': 'body_medicine', 'noun.state': 'body_medicine', 'noun.feeling': 'emotion_character', 'noun.attribute': 'emotion_character',
       'noun.person': 'people_occupations', 'noun.group': 'people_occupations', 'noun.location': 'land_agriculture', 'noun.object': 'land_agriculture',
       'noun.time': 'time', 'noun.quantity': 'measures_numbers', 'noun.possession': 'trade_finance', 'noun.communication': 'speech_writing',
       'noun.artifact': 'objects_tools', 'noun.act': 'making_work', 'noun.event': 'making_work',
       'verb.possession': 'transfer_possession', 'verb.motion': 'motion_travel', 'verb.communication': 'speech_writing',
       'verb.consumption': 'food_drink', 'verb.creation': 'making_work', 'verb.contact': 'making_work', 'verb.change': 'making_work',
       'verb.body': 'body_medicine', 'verb.emotion': 'emotion_character', 'verb.social': 'rulership_admin', 'verb.competition': 'military',
       'verb.perception': 'emotion_character', 'verb.cognition': 'emotion_character', 'verb.stative': 'other', 'verb.weather': 'other'}
_wn = None
def wn():
    global _wn
    if _wn is None:
        import nltk, os
        nltk.data.path.insert(0, os.environ.get('ST_NLTK', '/home/user/dl/nltk'))
        from nltk.corpus import wordnet; _wn = wordnet
    return _wn
def clean_gloss(g):
    g = re.sub(r'\(.*?\)|\[.*?\]', '', str(g or '')).strip().lower()
    g = re.split(r'[;,/]', g)[0].strip()
    g = re.sub(r'^(to|a|an|the|be)\s+', '', g)
    return g.strip(' ?"\'.')
HYPSET = None
def wordnet_domain(gloss, pos):
    """pos: 'N' / 'V' / 'AJ' (Oracc-style). Returns (domain, lexname)."""
    global HYPSET
    W = wn(); g = clean_gloss(gloss)
    if not g: return None, None
    if HYPSET is None: HYPSET = [(W.synset(s), d) for s, d in HYP]
    wpos = W.VERB if str(pos).startswith('V') else (W.ADJ if pos == 'AJ' else W.NOUN)
    ss = W.synsets(g.replace(' ', '_'), pos=wpos) or W.synsets(g.split()[-1], pos=wpos)
    if not ss and wpos != W.NOUN: ss = W.synsets(g.split()[-1], pos=W.NOUN)
    if not ss: return None, None
    if ss[0].pos() == 'n':
        for s in ss[:2]:
            clos = set(s.closure(lambda x: x.hypernyms() + x.instance_hypernyms())) | {s}
            for h, d in HYPSET:
                if h in clos: return d, s.lexname()
    ln = ss[0].lexname()
    return LEX.get(ln, 'other' if ln.startswith('adj') else None), ln
# seven macro groups for figures (8 colours max); the rest of 'other' stays grey
MACRO = {'livestock & food': ['animals', 'cereals', 'food_drink', 'plants_wood'],
         'materials & objects': ['textiles', 'metals_stones', 'oils_substances', 'objects_tools', 'buildings', 'water_boats'],
         'people & household': ['people_occupations', 'kinship_household'],
         'exchange, law & counting': ['trade_finance', 'transfer_possession', 'law', 'measures_numbers'],
         'state & war': ['rulership_admin', 'military'],
         'gods, omens & body': ['cult_divinity', 'divination_astral', 'body_medicine'],
         'land & movement': ['land_agriculture', 'motion_travel']}
MACRO_OF = {d: m for m, ds in MACRO.items() for d in ds}
