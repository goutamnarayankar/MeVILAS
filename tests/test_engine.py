import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from mevilas import assess_patient  # noqa: E402


class MeVILASTests(unittest.TestCase):
    def test_high_risk_escalates_and_vetoes_waiting(self):
        result = assess_patient({"clues": {
            "blood_biomarker_shift": 0.9,
            "imaging_abnormality": 0.9,
            "symptom_burden": 0.8,
            "family_history": 0.8,
            "age_risk": 0.7,
            "vital_instability": 0.85,
            "longitudinal_worsening": 0.9,
        }})
        self.assertEqual(result["risk_band"], "high")
        self.assertTrue(result["doctor_review_required"])
        waiting = [c for c in result["candidate_actions"] if c["name"] == "watchful_waiting"][0]
        self.assertTrue(waiting["safety_veto"])
        self.assertNotEqual(result["elected_action"]["name"], "watchful_waiting")

    def test_low_risk_does_not_urgently_escalate(self):
        result = assess_patient({"clues": {
            "blood_biomarker_shift": 0.05,
            "imaging_abnormality": 0.02,
            "symptom_burden": 0.05,
            "family_history": 0.1,
            "age_risk": 0.1,
            "vital_instability": 0.02,
            "longitudinal_worsening": 0.03,
        }, "protective": {"protective_lifestyle": 0.9, "normal_repeat_test": 0.9}})
        self.assertIn(result["risk_band"], {"low", "low_moderate"})
        self.assertNotEqual(result["elected_action"]["name"], "urgent_specialist_escalation")

    def test_missing_data_increases_uncertainty(self):
        sparse = assess_patient({"clues": {"blood_biomarker_shift": 0.7}})
        full = assess_patient({"clues": {
            "blood_biomarker_shift": 0.7,
            "imaging_abnormality": 0.6,
            "symptom_burden": 0.5,
            "family_history": 0.5,
            "age_risk": 0.4,
            "vital_instability": 0.3,
            "longitudinal_worsening": 0.6,
        }})
        self.assertGreater(sparse["uncertainty"], full["uncertainty"])

    def test_explanation_and_council_present(self):
        result = assess_patient({"clues": {"blood_biomarker_shift": 0.7, "imaging_abnormality": 0.6}})
        self.assertEqual(len(result["council_votes"]), 5)
        self.assertIn("why_this_action", result["explanation"])
        self.assertIn("Research prototype", result["disclaimer"])


if __name__ == "__main__":
    unittest.main()
