from __future__ import annotations

import unittest

from ahr_bibliometrics.optional_analyses import (
    _extract_json_object,
    _normalize_model_result,
    _normalize_llm_label,
    classify_stance_text,
    extract_phrase_hits,
)


class OptionalAnalysesTests(unittest.TestCase):
    def test_classify_pro_tumor_language(self) -> None:
        result = classify_stance_text(
            title_text="",
            abstract_text="AHR promotes tumor growth and metastasis in colorectal cancer cells.",
        )
        self.assertEqual(result["rule_label"], "pro_tumor")

    def test_classify_anti_tumor_language(self) -> None:
        result = classify_stance_text(
            title_text="",
            abstract_text="AHR suppresses tumor growth and enhances anti tumor immunity in melanoma.",
        )
        self.assertEqual(result["rule_label"], "anti_tumor")

    def test_classify_mixed_context_language(self) -> None:
        result = classify_stance_text(
            title_text="",
            abstract_text="AHR has a context dependent dual role in cancer and can be either pro tumor or anti tumor.",
        )
        self.assertEqual(result["rule_label"], "mixed_context")

    def test_title_fallback_when_abstract_unclear(self) -> None:
        result = classify_stance_text(
            title_text="AHR suppresses tumor growth in breast cancer",
            abstract_text="We discuss AHR in cancer.",
        )
        self.assertEqual(result["rule_label"], "anti_tumor")
        self.assertEqual(result["rule_source"], "title_fallback")

    def test_extract_phrase_hits_returns_curated_phrases(self) -> None:
        phrase_patterns = {
            "microbiome": [r"\bmicrobiome\b", r"\bmicrobiota\b"],
            "CYP1A1": [r"\bcyp1a1\b"],
            "tumor immunity": [r"\btumou?r immunity\b"],
        }
        hits = extract_phrase_hits(
            "the microbiota regulates cyp1a1 and tumor immunity in ahr biology",
            phrase_patterns,
        )
        self.assertEqual(hits, ["CYP1A1", "microbiome", "tumor immunity"])

    def test_extract_json_object_recovers_embedded_payload(self) -> None:
        payload = _extract_json_object('Here is the result: {"label":"anti_tumor","confidence":0.8}')
        self.assertEqual(payload["label"], "anti_tumor")
        self.assertEqual(payload["confidence"], 0.8)

    def test_normalize_llm_label_handles_variants(self) -> None:
        self.assertEqual(_normalize_llm_label("anti-tumor"), "anti_tumor")
        self.assertEqual(_normalize_llm_label("context dependent"), "mixed_context")
        self.assertEqual(_normalize_llm_label("something else"), "unclear")

    def test_normalize_model_result_marks_excluded_rows(self) -> None:
        result = _normalize_model_result(
            {
                "is_cancer_framing": False,
                "exclusion_reason": "incidental_cancer_mention",
                "ahr_signal_effect": "not_applicable",
                "label": "unclear",
                "confidence": 0.7,
            },
            {"model_name": "qwen2.5:3b", "prompt_version": "v5"},
            "abstract",
        )
        self.assertFalse(result["is_cancer_framing"])
        self.assertEqual(result["final_plot_label"], "excluded_not_cancer_framing")
        self.assertEqual(result["exclusion_reason"], "incidental_cancer_mention")

    def test_normalize_model_result_derives_label_from_signal_effect(self) -> None:
        result = _normalize_model_result(
            {
                "is_cancer_framing": True,
                "exclusion_reason": "none",
                "ahr_signal_effect": "worsens_cancer",
                "label": "anti_tumor",
                "confidence": 0.95,
            },
            {"model_name": "qwen2.5:7b", "prompt_version": "v8"},
            "abstract",
        )
        self.assertEqual(result["model_raw_label"], "anti_tumor")
        self.assertEqual(result["model_label"], "pro_tumor")
        self.assertEqual(result["final_plot_label"], "pro_tumor")


if __name__ == "__main__":
    unittest.main()
