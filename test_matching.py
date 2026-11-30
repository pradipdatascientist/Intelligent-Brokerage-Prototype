"""Regression and edge-case tests. Run: python -m unittest -v test_matching.py"""
import unittest
from dataclasses import replace
from matching_engine import (CASE_A,CASE_B,OPPORTUNITIES,match,eligibility,
                             preference_fit,keyword_baseline,availability_distance_baseline,extract_concepts)


def item(profile,role_id):
    return next(x for x in match(profile)['audit'] if x['id']==role_id)

class BrokerageTests(unittest.TestCase):
    def test_exactly_seven_fictional_roles(self): self.assertEqual(len(OPPORTUNITIES),7)
    def test_case_b_changes_only_mode(self):
        a,b=vars(CASE_A).copy(),vars(CASE_B).copy()
        a.pop('label');b.pop('label');a.pop('allow_online');b.pop('allow_online')
        self.assertEqual(a,b)
    def test_case_a_confirmed_top(self):
        self.assertEqual([x['id'] for x in match(CASE_A)['recommendations']],['digital-access','digital-facilitator'])
    def test_case_b_confirmed_top(self):
        self.assertEqual([x['id'] for x in match(CASE_B)['recommendations']],['digital-facilitator'])
    def test_case_b_excludes_online(self): self.assertEqual(item(CASE_B,'digital-access')['status'],'excluded')
    def test_cafe_time_excluded(self): self.assertEqual(item(CASE_A,'cafe-host')['status'],'excluded')
    def test_5_miles_excluded(self): self.assertEqual(item(CASE_A,'conversation')['status'],'excluded')
    def test_unknown_distance_stays_unconfirmed_at_all_limits(self):
        for miles in (0,1,3,10,100):
            with self.subTest(miles=miles):
                self.assertEqual(item(replace(CASE_A,max_miles=miles),'form-filling')['status'],'needs-review')
    def test_unknown_safeguarding_unconfirmed(self): self.assertEqual(item(CASE_A,'reading-mentor')['status'],'needs-review')
    def test_not_verified_safeguarding_excluded(self):
        self.assertEqual(item(replace(CASE_A,safeguarding='not-verified'),'reading-mentor')['status'],'excluded')
    def test_verified_safeguarding_becomes_eligible(self):
        self.assertEqual(item(replace(CASE_A,safeguarding='verified'),'reading-mentor')['status'],'eligible')
    def test_reduced_travel_limit_rejects_facilitator(self):
        self.assertEqual(item(replace(CASE_B,max_miles=0),'digital-facilitator')['status'],'excluded')
    def test_relaxed_travel_allows_conversation(self):
        self.assertEqual(item(replace(CASE_B,max_miles=5),'conversation')['status'],'eligible')
    def test_no_excluded_or_unconfirmed_in_recommendations(self):
        for profile in (CASE_A,CASE_B,replace(CASE_B,max_miles=0),replace(CASE_A,safeguarding='verified')):
            for rec in match(profile)['recommendations']:
                self.assertEqual(rec['status'],'eligible')
                self.assertGreater(rec['score'],0)
    def test_no_more_than_three(self):
        for v in (CASE_A,CASE_B,replace(CASE_A,max_miles=10)):
            self.assertLessEqual(len(match(v)['recommendations']),3)
    def test_missing_distance_not_promoted_to_confirmed(self):
        self.assertFalse(any(x['id']=='form-filling' for x in match(CASE_B)['recommendations']))
    def test_pending_queue_explains_required_check(self):
        pending=match(CASE_B)['requires_verification']
        self.assertEqual([x['id'] for x in pending],['form-filling','reading-mentor'])
        self.assertTrue(all(x['outstanding_checks'] for x in pending))
    def test_source_evidence_for_derived_concepts(self):
        for role in OPPORTUNITIES:
            self.assertEqual(set(role.derived_concepts),set(dict(role.concept_evidence)))
            for phrase in dict(role.concept_evidence).values():
                self.assertIn(phrase.lower(),role.activity.lower())
    def test_lexical_paraphrase_concept(self):
        digital=next(x for x in OPPORTUNITIES if x.id=='digital-access')
        forms=next(x for x in OPPORTUNITIES if x.id=='form-filling')
        self.assertIn('digital-support',digital.derived_concepts)
        self.assertIn('digital-support',forms.derived_concepts)
        self.assertNotIn('digital',forms.activity.lower())
    def test_no_overlap_not_recommended(self):
        self.assertEqual(item(CASE_A,'food-packer')['score'],0)
        self.assertFalse(any(x['id']=='food-packer' for x in match(CASE_A)['recommendations']))
    def test_preferences_are_editable(self):
        v=replace(CASE_B,wants_digital=False,wants_one_to_one=True)
        self.assertEqual(item(v,'digital-facilitator')['score'],0)
        self.assertEqual(item(v,'reading-mentor')['score'],35)
    def test_baselines_show_limits(self):
        self.assertIn('Youth reading mentor',availability_distance_baseline(CASE_B))
        self.assertIn('Form-filling volunteer',availability_distance_baseline(CASE_B))
        self.assertIn('Digital access buddy',[x[0] for x in keyword_baseline(CASE_B)[:3]])
    def test_zero_mile_unknown_still_pending(self):
        self.assertEqual(item(replace(CASE_B,max_miles=0),'form-filling')['status'],'needs-review')
    def test_unknown_travel_limit_cannot_pass(self):
        self.assertEqual(item(replace(CASE_B,max_miles=None),'digital-facilitator')['status'],'needs-review')
    def test_source_record_invariant(self):
        self.assertEqual([(r.title,r.day,r.period,r.mode,r.distance_miles) for r in OPPORTUNITIES],[
            ('Digital access buddy','Wed','evening','online',None),('Community café host','Tue','daytime','in-person',1),
            ('Youth reading mentor','Thu','evening','in-person',2),('Food parcel packer','Tue','evening','in-person',2),
            ('Conversation partner','Mon','evening','in-person',5),('Form-filling volunteer','Thu','evening','in-person',None),
            ('Digital skills facilitator','Fri','evening','in-person',1)])

class DerivedLogicTests(unittest.TestCase):
    def test_new_paraphrase_without_manual_labels(self):
        concepts, evidence = extract_concepts('Provide computer help one on one with web forms')
        self.assertIn('digital-support', concepts)
        self.assertIn('one-to-one', concepts)
        self.assertIn('form-assistance', concepts)
        self.assertEqual(dict(evidence)['digital-support'], 'computer help')

    def test_unknown_wording_does_not_invent_a_tag(self):
        self.assertEqual(extract_concepts('Meet residents in a garden')[0], ())

    def test_baseline_changes_with_volunteer_text(self):
        from dataclasses import replace
        original = keyword_baseline(CASE_A)
        modified = keyword_baseline(replace(CASE_A, interests_text='pack parcels with team'))
        self.assertNotEqual(original, modified)
        self.assertEqual(modified[0][0], 'Food parcel packer')

    def test_derived_tags_change_if_description_changes(self):
        from dataclasses import replace
        original = next(r for r in OPPORTUNITIES if r.id == 'form-filling')
        alternative = replace(original, activity='Welcome visitors to the library')
        self.assertNotIn('digital-support', alternative.derived_concepts)
        self.assertNotIn('one-to-one', alternative.derived_concepts)

    def test_excluded_roles_never_in_any_actionable_recommendation(self):
        for volunteer in (CASE_A, CASE_B, replace(CASE_B, max_miles=0),
                          replace(CASE_A, safeguarding='not-verified')):
            response = match(volunteer)
            excluded = {item['id'] for item in response['audit'] if item['status'] == 'excluded'}
            self.assertFalse(excluded.intersection({item['id'] for item in response['recommendations']}))
            self.assertFalse(excluded.intersection({item['id'] for item in response['requires_verification']}))

if __name__=='__main__':unittest.main()

# Additional coverage for the independent-language and input-parsing changes.
class LanguageCoverageTests(unittest.TestCase):
    def test_internet_tablet_lexicon_extension(self):
        concepts, evidence = extract_concepts('Show residents how to use the internet on a tablet')
        self.assertIn('digital-support', concepts)
        self.assertIn(dict(evidence)['digital-support'].casefold(),
                      'show residents how to use the internet on a tablet')

    def test_technology_synonym_coverage(self):
        self.assertIn('digital-support', extract_concepts('Assist neighbours using technology')[0])

    def test_volunteer_interests_drive_matching_without_flags(self):
        from matching_engine import infer_volunteer_interests, active_preferences
        p = replace(CASE_B, interests_text='I want to help someone one-to-one with digital skills',
                    wants_digital=None, wants_one_to_one=None)
        self.assertEqual(active_preferences(p), {'digital-support':True, 'one-to-one':True})
        self.assertEqual(item(p,'form-filling')['score'], 95)
        self.assertTrue(infer_volunteer_interests(p.interests_text))

    def test_volunteer_only_one_to_one_changes_fit(self):
        p = replace(CASE_B, interests_text='I prefer one on one work',
                    wants_digital=None, wants_one_to_one=None)
        self.assertEqual(item(p,'digital-facilitator')['score'], 0)
        self.assertEqual(item(p,'reading-mentor')['score'], 35)

    def test_online_is_fine_is_mode_not_digital_preference(self):
        from matching_engine import infer_volunteer_interests
        self.assertEqual(infer_volunteer_interests('Online is fine, but I cannot travel over three miles.'), {})
        p = replace(CASE_A, interests_text='Online is fine', wants_digital=None, wants_one_to_one=None)
        self.assertEqual(item(p,'digital-access')['score'], 0)

    def test_explicit_flag_overrides_interpreted_text(self):
        p = replace(CASE_B, interests_text='digital support one to one', wants_digital=False)
        self.assertEqual(item(p,'form-filling')['score'],35)

    def test_derived_evidence_matches_verbatim_for_all_listing_concepts(self):
        for role in OPPORTUNITIES:
            for source in dict(role.concept_evidence).values():
                self.assertIn(source, role.activity)

    def test_weekend_is_supported_for_custom_role_and_volunteer(self):
        from matching_engine import Opportunity
        role = Opportunity('weekend-digital','Weekend tablet buddy','Show people how to use the internet on a tablet',
                           'Sat','evening','in-person',2,'None listed','none')
        p = replace(CASE_B, days=frozenset({'Sat'}))
        self.assertEqual(eligibility(role,p)['status'],'eligible')
        self.assertEqual(match(p, records=(role,))['recommendations'][0]['id'],'weekend-digital')

    def test_absent_interest_does_not_invent_a_preference(self):
        p = replace(CASE_B, interests_text='I am free on Thursday evenings.',
                    wants_digital=None,wants_one_to_one=None)
        self.assertEqual(match(p)['recommendations'], [])

    def test_case_b_has_identical_non_mode_inputs(self):
        a,b=vars(CASE_A).copy(),vars(CASE_B).copy()
        for key in ('label','allow_online'):
            a.pop(key);b.pop(key)
        self.assertEqual(a,b)


class VocabularyLimitsTests(unittest.TestCase):
    def test_craft_club_tablet_not_digital(self):
        self.assertNotIn('digital-support', extract_concepts('Run a tablet-making craft club for children')[0])

    def test_computer_room_stock_not_digital(self):
        self.assertNotIn('digital-support', extract_concepts('Supervise the computer room keys and stock cupboard')[0])

    def test_video_call_support(self):
        self.assertIn('digital-support', extract_concepts('Teach older neighbours to video call their grandchildren')[0])

    def test_benefits_website_support(self):
        self.assertIn('digital-support', extract_concepts('Help people sign up for benefits on the council website')[0])

    def test_email_mobile_support(self):
        self.assertIn('digital-support', extract_concepts('Help residents set up email on their mobiles')[0])

    def test_volunteer_phone_email_personal_interest(self):
        from matching_engine import infer_volunteer_interests
        d = infer_volunteer_interests('I enjoy helping people with their phones and emails, working with them personally')
        self.assertIn('digital-support', d)
        self.assertIn('one-to-one', d)

    def test_original_cases_unchanged(self):
        self.assertEqual([x['id'] for x in match(CASE_A)['recommendations']], ['digital-access','digital-facilitator'])
        self.assertEqual([x['id'] for x in match(CASE_B)['recommendations']], ['digital-facilitator'])
