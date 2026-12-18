import json
from unittest.mock import patch
from django.test import TestCase

from ai_engine.services import (
    AIConfigurationError,
    AIGenerationError,
    AIProviderUnavailableError,
    GeminiQuestionGenerator,
    build_material_explain_prompt,
)
from ai_engine.validators import AIValidationError, validate_ai_questions_payload


VALID_PAYLOAD = {
    'questions': [
        {
            'question': 'Which protocol provides reliable delivery?',
            'options': {'A': 'UDP', 'B': 'TCP', 'C': 'IP', 'D': 'ARP'},
            'correct_option': 'B',
            'explanation': 'TCP uses acknowledgments and sequence numbers for reliability.',
            'topic': 'Transport Layer',
            'difficulty': 'easy',
        },
        {
            'question': 'What does DNS resolve?',
            'options': {'A': 'Ports to MACs', 'B': 'Hostnames to IP addresses', 'C': 'Packets to frames', 'D': 'None'},
            'correct_option': 'B',
            'explanation': 'DNS maps human-readable domain names to IP addresses.',
            'topic': 'Application Layer',
            'difficulty': 'medium',
        },
    ]
}


class AIEngineTests(TestCase):
    def test_validate_valid_json_and_strip_fences(self):
        fenced = f"```json\n{json.dumps(VALID_PAYLOAD)}\n```"
        questions = validate_ai_questions_payload(fenced)
        self.assertEqual(len(questions), 2)
        self.assertEqual(questions[0]['correct_option'], 'B')

    def test_reject_invalid_options_or_correct_option(self):
        bad_payload = {
            'questions': [
                {
                    'question': 'Broken?',
                    'options': {'A': '1', 'B': '2', 'C': '3'},  # missing D
                    'correct_option': 'B',
                    'explanation': 'Exp',
                    'topic': 'Topic',
                    'difficulty': 'easy',
                }
            ]
        }
        with self.assertRaises(AIValidationError):
            validate_ai_questions_payload(json.dumps(bad_payload))

        bad_correct = {
            'questions': [
                {
                    'question': 'Broken correct?',
                    'options': {'A': '1', 'B': '2', 'C': '3', 'D': '4'},
                    'correct_option': 'Z',
                    'explanation': 'Exp',
                    'topic': 'Topic',
                    'difficulty': 'easy',
                }
            ]
        }
        with self.assertRaises(AIValidationError):
            validate_ai_questions_payload(json.dumps(bad_correct))

    def test_missing_api_key_raises_config_error(self):
        generator = GeminiQuestionGenerator(api_key='your-gemini-api-key')
        with self.assertRaises(AIConfigurationError):
            generator.generate_questions('Some study text', 5, 'easy')

    def test_single_controlled_retry_on_malformed_json(self):
        generator = GeminiQuestionGenerator(api_key='real-looking-test-key')
        with patch.object(
            generator,
            '_call_gemini',
            side_effect=['{not valid json', json.dumps(VALID_PAYLOAD)],
        ) as mock_call:
            result = generator.generate_questions('TCP and DNS notes.', 2, 'mixed')
            self.assertEqual(mock_call.call_count, 2)
            self.assertEqual(len(result['questions']), 2)
            self.assertFalse(result['used_fallback'])

    def test_retry_exhaustion_raises_generation_error(self):
        generator = GeminiQuestionGenerator(api_key='real-looking-test-key')
        with patch.object(
            generator,
            '_call_gemini',
            side_effect=['bad json 1', 'bad json 2'],
        ) as mock_call:
            with self.assertRaises(AIGenerationError):
                generator.generate_questions('TCP notes.', 2, 'easy')
            self.assertEqual(mock_call.call_count, 2)

    def test_material_explain_prompt_includes_exam_rules_and_text(self):
        prompt = build_material_explain_prompt(
            'SE Question Bank',
            '1. Explain Spiral Model with diagram.\n2. Define CRC card.',
        )
        self.assertIn('RULE 1:', prompt)
        self.assertIn('RULE 2:', prompt)
        self.assertIn('### Q[Number]. [Full Question Text]', prompt)
        self.assertIn('5 to 6 mark university exam', prompt)
        self.assertIn('1. Explain Spiral Model with diagram.', prompt)

    def test_timeout_raises_provider_unavailable(self):
        generator = GeminiQuestionGenerator(api_key='real-looking-test-key')
        with patch.object(generator, '_call_gemini', side_effect=TimeoutError('timed out')):
            with self.assertRaises(AIProviderUnavailableError):
                generator.generate_questions('TCP notes.', 2, 'easy')
