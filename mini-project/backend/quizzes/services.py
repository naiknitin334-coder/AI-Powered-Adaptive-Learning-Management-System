from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from quizzes.models import AttemptAnswer, Question, Quiz, QuizAttempt, QuizQuestion


def create_quiz_from_generated_questions(
    owner,
    material=None,
    generated_questions: list[dict] = None,
    title: str = '',
    difficulty: str = 'mixed',
    duration_seconds: int = 900,
    course=None,
    module=None,
    lesson=None,
) -> Quiz:
    """Persist validated AI questions and link them to a new Quiz atomically."""
    generated_questions = generated_questions or []
    with transaction.atomic():
        quiz = Quiz.objects.create(
            owner=owner,
            material=material,
            course=course,
            module=module,
            lesson=lesson,
            title=title[:255],
            difficulty=difficulty,
            question_count=len(generated_questions),
            duration_seconds=duration_seconds,
        )
        for position, item in enumerate(generated_questions, start=1):
            question = Question.objects.create(
                owner=owner,
                material=material,
                course=course,
                module=module,
                lesson=lesson,
                question_text=item['question'],
                option_a=item['options']['A'],
                option_b=item['options']['B'],
                option_c=item['options']['C'],
                option_d=item['options']['D'],
                correct_option=item['correct_option'],
                explanation=item['explanation'],
                topic=item['topic'],
                difficulty=item['difficulty'],
            )
            QuizQuestion.objects.create(
                quiz=quiz,
                question=question,
                position=position,
            )
        return quiz


def get_attempt_remaining_seconds(attempt: QuizAttempt) -> int:
    if attempt.status != QuizAttempt.STATUS_IN_PROGRESS:
        return 0
    deadline = attempt.started_at + timedelta(seconds=attempt.quiz.duration_seconds)
    remaining = int((deadline - timezone.now()).total_seconds())
    return max(0, remaining)


def score_quiz_attempt(attempt: QuizAttempt, raw_answers, expired: bool = False) -> QuizAttempt:
    """
    Score a QuizAttempt on the backend.
    raw_answers may be a dict {str(question_id): 'A'} or a list [{'question_id': id, 'selected_option': 'A'}].
    """
    normalized_answers = {}
    if isinstance(raw_answers, dict):
        for q_id, opt in raw_answers.items():
            try:
                normalized_answers[int(q_id)] = (opt or '').strip().upper() or None
            except (TypeError, ValueError):
                continue
    elif isinstance(raw_answers, list):
        for entry in raw_answers:
            if not isinstance(entry, dict):
                continue
            try:
                q_id = int(entry.get('question_id'))
            except (TypeError, ValueError):
                continue
            opt = entry.get('selected_option')
            normalized_answers[q_id] = (opt or '').strip().upper() or None if isinstance(opt, str) else None

    quiz_questions = list(
        attempt.quiz.quiz_questions.select_related('question').order_by('position')
    )
    total_marks = len(quiz_questions)
    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0

    with transaction.atomic():
        # Clear any draft answers and store final scored answers
        attempt.answers.all().delete()
        answer_rows = []

        for qq in quiz_questions:
            q = qq.question
            selected = normalized_answers.get(q.id)
            if selected not in ('A', 'B', 'C', 'D'):
                selected = None

            if selected is None:
                is_correct = False
                unanswered_count += 1
            elif selected == q.correct_option:
                is_correct = True
                correct_count += 1
            else:
                is_correct = False
                incorrect_count += 1

            answer_rows.append(
                AttemptAnswer(
                    attempt=attempt,
                    question=q,
                    selected_option=selected,
                    is_correct=is_correct,
                )
            )

        AttemptAnswer.objects.bulk_create(answer_rows)

        accuracy = round((correct_count / total_marks) * 100, 2) if total_marks > 0 else 0.0
        attempt.score = correct_count
        attempt.total_marks = total_marks
        attempt.correct_count = correct_count
        attempt.incorrect_count = incorrect_count
        attempt.unanswered_count = unanswered_count
        attempt.accuracy = accuracy
        attempt.submitted_at = timezone.now()
        attempt.status = QuizAttempt.STATUS_EXPIRED if expired else QuizAttempt.STATUS_SUBMITTED
        attempt.save(
            update_fields=[
                'score',
                'total_marks',
                'correct_count',
                'incorrect_count',
                'unanswered_count',
                'accuracy',
                'submitted_at',
                'status',
            ]
        )
        from quizzes.certificates import issue_certificate_for_attempt
        issue_certificate_for_attempt(attempt)
    return attempt
