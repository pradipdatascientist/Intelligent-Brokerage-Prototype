"""TeamKinetic x NTU: fictional, explainable volunteering broker.
Python 3.8+ standard library only. No real personal data or API requests.
"""
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Set, Tuple
import argparse
import json
import re

DAYS = frozenset(('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'))
WEEKDAYS = frozenset(('Mon', 'Tue', 'Wed', 'Thu', 'Fri'))
WEIGHTS = {'digital-support': 60, 'one-to-one': 35}  # provisional, not empirically validated
STRONG_THRESHOLD = 90

# Small, inspectable wording-to-concept rules. These are developer-created hypotheses,
# not language-model embeddings; longer phrases are matched first and evidence is quoted.
CONCEPT_LEXICON = {
    'digital-support': ('get online', 'online forms', 'smartphone basics', 'digital skills',
                        'internet access', 'web forms', 'using apps', 'computer help',
                        'use the internet', 'on a tablet', 'digital devices',
                        'using technology', 'using a computer', 'using a phone', 'using websites',
                        'video call', 'set up email', 'sign up for benefits', 'council website',
                        'help with email', 'using mobiles', 'mobile phone', 'using a smartphone'),
    'one-to-one': ('individually', 'one to one', 'one-to-one', '1-to-1', 'one on one',
                   'one on one basis', 'personally with each', 'each person individually'),
    'adult-support': ('adults',),
    'hospitality': ('serve refreshments', 'welcome visitors'),
    'social-contact': ('welcome visitors',),
    'mentoring': ('support young readers', 'reading guidance', 'reading mentor'),
    'literacy': ('readers', 'reading guidance'),
    'teamwork': ('alongside a small team', 'working in a team'),
    'logistics': ('pack parcels',),
    'language-support': ('practise english', 'english conversation'),
    'form-assistance': ('online forms', 'web forms'),
    'group-facilitation': ('group session',),
    'teaching': ('lead a group session', 'teach smartphone'),
}


def extract_concepts(description: str) -> Tuple[Tuple[str, ...], Tuple[Tuple[str, str], ...]]:
    """Return inferred concepts and verbatim supporting phrases from listing text."""
    normalized = description.casefold()
    evidence = []
    for concept, expressions in CONCEPT_LEXICON.items():
        hits = [(normalized.find(phrase.casefold()), phrase) for phrase in expressions
                if phrase.casefold() in normalized]
        if hits:
            position, phrase = sorted(hits, key=lambda x: (-len(x[1]), x[0]))[0]
            evidence.append((concept, description[position:position + len(phrase)]))
    return tuple(concept for concept, _ in evidence), tuple(evidence)


@dataclass(frozen=True)
class Opportunity:
    id: str
    title: str
    activity: str
    day: str
    period: str
    mode: str
    distance_miles: Optional[float]
    requirement: str
    requirement_type: str

    @property
    def derived_concepts(self) -> Tuple[str, ...]:
        return extract_concepts(self.activity)[0]

    @property
    def concept_evidence(self) -> Tuple[Tuple[str, str], ...]:
        return extract_concepts(self.activity)[1]

# Source fields retain the seven listings in the candidate pack.
# Concepts are computed at runtime from activity text, not typed onto each record.
OPPORTUNITIES: Tuple[Opportunity, ...] = (
    Opportunity('digital-access', 'Digital access buddy',
        'Support adults individually to get online and use everyday services',
        'Wed', 'evening', 'online', None, 'None listed', 'none'),
    Opportunity('cafe-host', 'Community café host',
        'Welcome visitors and serve refreshments',
        'Tue', 'daytime', 'in-person', 1, 'None listed', 'none'),
    Opportunity('reading-mentor', 'Youth reading mentor',
        'Support young readers, one to one',
        'Thu', 'evening', 'in-person', 2, 'Verified safeguarding clearance', 'safeguarding'),
    Opportunity('food-packer', 'Food parcel packer',
        'Pack parcels alongside a small team',
        'Tue', 'evening', 'in-person', 2, 'None listed', 'none'),
    Opportunity('conversation', 'Conversation partner',
        'Help adults practise English individually',
        'Mon', 'evening', 'in-person', 5, 'None listed', 'none'),
    Opportunity('form-filling', 'Form-filling volunteer',
        'Help people individually with online forms',
        'Thu', 'evening', 'in-person', None, 'None listed', 'none'),
    Opportunity('digital-facilitator', 'Digital skills facilitator',
        'Lead a group session on smartphone basics',
        'Fri', 'evening', 'in-person', 1, 'None listed', 'none'),
)

@dataclass(frozen=True)
class Volunteer:
    label: str = 'Custom volunteer'
    days: frozenset = field(default_factory=lambda: WEEKDAYS)
    period: str = 'evening'
    allow_online: bool = True
    max_miles: Optional[float] = 3
    safeguarding: str = 'unknown'  # verified, unknown, not-verified
    wants_digital: Optional[bool] = None  # None: infer from interests_text; bool: explicit override
    wants_one_to_one: Optional[bool] = None
    interests_text: str = 'I would like to help people one to one using my digital support skills.'

# Volunteer language is interpreted separately from opportunity descriptions, using the
# SAME concept IDs. We do not treat an isolated word "online" as a digital-support
# interest, because "Online is fine" states delivery permission, not a preference.
VOLUNTEER_INTEREST_LEXICON = {
    'digital-support': ('digital support', 'digital skills', 'computer skills', 'technology skills',
                        'help with technology', 'help with computers', 'using the internet',
                        'teach computer', 'help people online', 'digital literacy', 'web forms',
                        'with their phones and emails', 'with phones and emails',
                        'using email', 'set up email', 'video calls', 'mobile phones',
                        'with their smartphones', 'help people with their phones'),
    'one-to-one': ('one to one', 'one-to-one', '1-to-1', 'one on one', 'individually',
                   'individual support', 'personally with someone',
                   'working with them personally', 'work with them personally',
                   'helping someone personally'),
}


def infer_volunteer_interests(text: str) -> Dict[str, str]:
    """Extract preference concepts with verbatim support; never infer delivery mode."""
    normalized = text.casefold()
    found = {}
    for concept, phrases in VOLUNTEER_INTEREST_LEXICON.items():
        matches = [(normalized.find(p),p) for p in phrases if p in normalized]
        if matches:
            index, phrase = sorted(matches, key=lambda e: (-len(e[1]), e[0]))[0]
            found[concept] = text[index:index+len(phrase)]
    return found


def active_preferences(volunteer: Volunteer) -> Dict[str, bool]:
    inferred = infer_volunteer_interests(volunteer.interests_text)
    return {
        'digital-support': bool(inferred.get('digital-support')) if volunteer.wants_digital is None else volunteer.wants_digital,
        'one-to-one': bool(inferred.get('one-to-one')) if volunteer.wants_one_to_one is None else volunteer.wants_one_to_one,
    }


CASE_A = Volunteer(label='Case A - online or in person')
CASE_B = replace(CASE_A, label='Case B - in person only', allow_online=False)


def eligibility(role: Opportunity, volunteer: Volunteer) -> Dict:
    excluded, pending = [], []
    if role.day not in volunteer.days or role.period != volunteer.period:
        excluded.append('Availability mismatch: {} {}.'.format(role.day, role.period))
    if role.mode == 'online' and not volunteer.allow_online:
        excluded.append('Online volunteering is not permitted.')
    if role.mode == 'in-person':
        if role.distance_miles is None:
            pending.append('Distance not recorded: coordinator must confirm it is within the travel limit.')
        elif volunteer.max_miles is None:
            pending.append('Volunteer travel limit is unknown: confirm before referral.')
        elif role.distance_miles > volunteer.max_miles:
            excluded.append('Distance {} miles exceeds travel limit {} miles.'.format(role.distance_miles,volunteer.max_miles))
    if role.requirement_type == 'safeguarding':
        if volunteer.safeguarding == 'not-verified':
            excluded.append('Verified safeguarding clearance is required but not held.')
        elif volunteer.safeguarding == 'unknown':
            pending.append('Safeguarding clearance is unconfirmed: verify before referral.')
    return {'status': 'excluded' if excluded else 'needs-review' if pending else 'eligible',
            'exclusions': excluded, 'checks': pending}


def preference_fit(role: Opportunity, volunteer: Volunteer) -> Dict:
    score, evidence, gaps = 0, [], []
    prefs = active_preferences(volunteer)
    for concept, wanted, name in (
        ('digital-support',prefs['digital-support'],'digital support'),
        ('one-to-one',prefs['one-to-one'],'one-to-one help')):
        if not wanted:
            continue
        if concept in role.derived_concepts:
            score += WEIGHTS[concept]
            phrase = dict(role.concept_evidence).get(concept, 'not traced')
            evidence.append('{} (source: "{}")'.format(name,phrase))
        else:
            gaps.append('{} not established by listing'.format(name))
    if prefs['one-to-one'] and 'group-facilitation' in role.derived_concepts:
        gaps.append('Group session, rather than one-to-one support')
    return {'score': score, 'evidence': evidence, 'gaps': gaps}


def match(volunteer: Volunteer, records=OPPORTUNITIES) -> Dict:
    if volunteer.safeguarding not in ('verified','unknown','not-verified'):
        raise ValueError('safeguarding must be verified, unknown or not-verified')
    if volunteer.max_miles is not None and volunteer.max_miles < 0:
        raise ValueError('travel limit cannot be negative')
    audit = []
    for position,role in enumerate(records):
        rule = eligibility(role,volunteer)
        fit = preference_fit(role,volunteer)
        label = 'strong' if fit['score'] >= STRONG_THRESHOLD else 'weaker'
        audit.append({'role':role.title,'id':role.id, 'position':position,
                      'status':rule['status'],'score':fit['score'], 'fit_tier':label if fit['score'] else 'no stated preference overlap',
                      'source':{'activity':role.activity,'day':role.day,'period':role.period,
                                'mode':role.mode,'distance_miles':role.distance_miles,'requirement':role.requirement},
                      'derived':{'concepts':list(role.derived_concepts),
                                 'evidence':dict(role.concept_evidence)},
                      'reasons':fit['evidence'],'limitations':fit['gaps'],
                      'outstanding_checks':rule['checks'],'exclusions':rule['exclusions']})
    sortkey = lambda x:(-x['score'],x['position'])
    confirmed = sorted((r for r in audit if r['status']=='eligible' and r['score']>0),key=sortkey)[:3]
    pending = sorted((r for r in audit if r['status']=='needs-review' and r['score']>0),key=sortkey)
    return {'profile':volunteer,'interpreted_preferences':active_preferences(volunteer),
            'preference_text_evidence':infer_volunteer_interests(volunteer.interests_text),
            'recommendations':confirmed,'requires_verification':pending,'audit':audit}


STOPWORDS = frozenset(('a','an','and','are','as','at','be','by','can','for','from','have',
    'i','in','is','it','like','me','my','of','on','or','the','to','using','want','would','with',
    'people','help','ideally','already','one','only','do','not'))


def keyword_baseline(volunteer: Volunteer):
    """Literal token baseline; built from the volunteer's own editable interest text.

    Deliberately ignores constraints and synonyms. It is *not* the matching model.
    """
    terms = set(re.findall(r'[a-z]+', volunteer.interests_text.casefold())) - STOPWORDS
    out = []
    for position, role in enumerate(OPPORTUNITIES):
        words = set(re.findall(r'[a-z]+', (role.title + ' ' + role.activity).casefold()))
        out.append((len(terms & words), position, role.title))
    return [(title, n) for n, idx, title in sorted(out, key=lambda x: (-x[0], x[1]))]


def availability_distance_baseline(volunteer: Volunteer):
    # Intentionally unsafe: treats unknown distance as pass; ignores safeguarding.
    out=[]
    for r in OPPORTUNITIES:
        if r.day not in volunteer.days or r.period != volunteer.period: continue
        if r.mode=='online' and not volunteer.allow_online: continue
        if r.mode=='in-person' and r.distance_miles is not None and volunteer.max_miles is not None and r.distance_miles>volunteer.max_miles:continue
        out.append(r.title)
    return out


def display(volunteer: Volunteer) -> None:
    result=match(volunteer)
    print('\n=== {} ==='.format(volunteer.label))
    print('Online: {} | max distance: {} miles | safeguarding: {}'.format(volunteer.allow_online,volunteer.max_miles,volunteer.safeguarding))
    print('Volunteer interests: {}'.format(volunteer.interests_text))
    print('Interpreted preferences: {} | Text evidence: {}'.format(result['interpreted_preferences'], result['preference_text_evidence']))
    print('\nCONFIRMED RECOMMENDATIONS (up to three; eligible + matching a stated preference)')
    for rank,item in enumerate(result['recommendations'],1):
        print('{}. {} | {} fit | {} points'.format(rank,item['role'],item['fit_tier'],item['score']))
        print('   Why: {}'.format('; '.join(item['reasons'])))
        if item['limitations']: print('   Trade-off: {}'.format('; '.join(item['limitations'])))
    if not result['recommendations']: print('  No confirmed, preference-relevant matches.')
    print('\nPOTENTIAL MATCHES — ELIGIBILITY NOT YET CONFIRMED')
    for item in result['requires_verification']:
        print('- {} | {} points | {}'.format(item['role'],item['score'],'; '.join(item['outstanding_checks'])))
    if not result['requires_verification']: print('  None.')
    print('\nFULL AUDIT (including filtered and no-overlap records)')
    for item in result['audit']:
        explain='; '.join(item['exclusions'] or item['outstanding_checks'] or item['reasons'])
        print('- {}: {} / {} points. {}'.format(item['role'],item['status'],item['score'],explain))
    print('\nBASELINE: exact keyword (ignores constraints): {}'.format(keyword_baseline(volunteer)[:3]))
    print('BASELINE: availability + distance only (unknown distance passes): {}'.format(availability_distance_baseline(volunteer)))


def main():
    parser=argparse.ArgumentParser(description='Explainable volunteer brokerage: fictional KTP data')
    parser.add_argument('--case',choices=('A','B'),default='A')
    parser.add_argument('--max-miles',type=float)
    parser.add_argument('--safeguarding',choices=('verified','unknown','not-verified'))
    parser.add_argument('--online',choices=('yes','no'))
    parser.add_argument('--days',help='Comma-separated days: Mon,Tue,Wed,Thu,Fri,Sat,Sun')
    parser.add_argument('--digital',choices=('yes','no'))
    parser.add_argument('--one-to-one',choices=('yes','no'))
    parser.add_argument('--interests',help='Volunteer interest text used by matching engine and keyword baseline; explicit --digital/--one-to-one overrides')
    parser.add_argument('--json',action='store_true',help='Machine-readable output')
    args=parser.parse_args()
    v=CASE_A if args.case=='A' else CASE_B
    options={}
    if args.max_miles is not None:options['max_miles']=args.max_miles
    if args.safeguarding is not None:options['safeguarding']=args.safeguarding
    if args.online is not None:options['allow_online']=(args.online=='yes')
    if args.digital is not None:options['wants_digital']=(args.digital=='yes')
    if args.one_to_one is not None:options['wants_one_to_one']=(args.one_to_one=='yes')
    if args.interests is not None:options['interests_text']=args.interests
    if args.days is not None:
        ds=frozenset(x.strip().title() for x in args.days.split(','))
        if not ds or not ds.issubset(DAYS):parser.error('days must be Mon,Tue,Wed,Thu,Fri,Sat,Sun')
        options['days']=ds
    v=replace(v,**options)
    if args.json:
        result=match(v)
        result['profile']={**vars(v),'days':sorted(v.days)}
        print(json.dumps(result,indent=2,ensure_ascii=False))
    else:display(v)

if __name__=='__main__':main()
