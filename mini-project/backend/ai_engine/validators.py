import json
import re

ALLOWED_OPTIONS = {'A', 'B', 'C', 'D'}
ALLOWED_DIFFICULTIES = {'easy', 'medium', 'hard'}


class AIValidationError(Exception):
    """Raised when AI output does not conform to the required MCQ JSON schema."""


def _strip_code_fences(raw_text: str) -> str:
    text = (raw_text or '').strip()
    fence_match = re.match(r'^```(?:json)?\s*(.*?)\s*```$', text, re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return text


def validate_ai_questions_payload(raw_text: str) -> list[dict]:
    """
    Validate raw JSON text returned by the AI provider and return normalized question dicts.
    Raises AIValidationError on malformed JSON, missing fields, invalid options, or empty results.
    """
    cleaned = _strip_code_fences(raw_text)
    if not cleaned:
        raise AIValidationError('AI returned an empty response.')

    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise AIValidationError(f'AI returned invalid JSON: {exc.msg}') from exc

    if not isinstance(payload, dict) or 'questions' not in payload:
        raise AIValidationError('AI response must be a JSON object containing a "questions" list.')

    raw_questions = payload['questions']
    if not isinstance(raw_questions, list) or len(raw_questions) == 0:
        raise AIValidationError('AI response "questions" must be a non-empty list.')

    validated = []
    seen_questions = set()

    for idx, item in enumerate(raw_questions, start=1):
        if not isinstance(item, dict):
            raise AIValidationError(f'Question #{idx} must be a JSON object.')

        question_text = item.get('question')
        if not isinstance(question_text, str) or not question_text.strip():
            raise AIValidationError(f'Question #{idx} is missing valid "question" text.')
        question_text = ' '.join(question_text.strip().split())

        options = item.get('options')
        if not isinstance(options, dict) or set(options.keys()) != ALLOWED_OPTIONS:
            raise AIValidationError(f'Question #{idx} must have exactly four options: A, B, C, and D.')

        normalized_options = {}
        for key in ('A', 'B', 'C', 'D'):
            opt_val = options.get(key)
            if not isinstance(opt_val, str) or not opt_val.strip():
                raise AIValidationError(f'Question #{idx} option "{key}" must be a non-empty string.')
            normalized_options[key] = opt_val.strip()[:500]

        correct_option = item.get('correct_option')
        if not isinstance(correct_option, str) or correct_option.strip().upper() not in ALLOWED_OPTIONS:
            raise AIValidationError(f'Question #{idx} has invalid "correct_option".')
        correct_option = correct_option.strip().upper()

        explanation = item.get('explanation')
        if not isinstance(explanation, str) or not explanation.strip():
            raise AIValidationError(f'Question #{idx} is missing a valid "explanation".')
        explanation = explanation.strip()

        topic = item.get('topic')
        if not isinstance(topic, str) or not topic.strip():
            raise AIValidationError(f'Question #{idx} is missing a valid "topic".')
        topic = topic.strip()[:150]

        difficulty = item.get('difficulty')
        if not isinstance(difficulty, str) or difficulty.strip().lower() not in ALLOWED_DIFFICULTIES:
            raise AIValidationError(f'Question #{idx} has invalid "difficulty".')
        difficulty = difficulty.strip().lower()

        dedupe_key = question_text.lower()
        if dedupe_key in seen_questions:
            continue
        seen_questions.add(dedupe_key)

        validated.append({
            'question': question_text,
            'options': normalized_options,
            'correct_option': correct_option,
            'explanation': explanation,
            'topic': topic,
            'difficulty': difficulty,
        })

    if not validated:
        raise AIValidationError('AI response contained no unique valid questions.')

    return validated
