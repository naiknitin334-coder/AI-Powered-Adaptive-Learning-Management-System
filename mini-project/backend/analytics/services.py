from collections import defaultdict
from django.conf import settings
from materials.models import Material
from quizzes.models import AttemptAnswer, Quiz, QuizAttempt


def get_analytics_thresholds() -> dict:
    return {
        'weak_below': float(getattr(settings, 'WEAK_TOPIC_THRESHOLD', 50)),
        'practice_below': float(getattr(settings, 'PRACTICE_TOPIC_THRESHOLD', 75)),
        'min_sample': int(getattr(settings, 'MIN_TOPIC_SAMPLE', 3)),
    }


def classify_topic(accuracy: float, attempted_count: int, thresholds: dict | None = None) -> dict:
    cfg = thresholds or get_analytics_thresholds()
    min_sample = cfg['min_sample']
    weak_below = cfg['weak_below']
    practice_below = cfg['practice_below']

    if attempted_count < min_sample:
        return {
            'classification': 'insufficient_data',
            'classification_label': 'Not enough data',
            'suggested_action': f'Attempt at least {min_sample} questions in this topic for reliable classification.',
            'has_sufficient_sample': False,
        }
    if accuracy < weak_below:
        return {
            'classification': 'needs_revision',
            'classification_label': 'Needs revision',
            'suggested_action': 'Review fundamentals and explanations',
            'has_sufficient_sample': True,
        }
    if accuracy < practice_below:
        return {
            'classification': 'needs_practice',
            'classification_label': 'Needs practice',
            'suggested_action': 'Attempt additional practice questions',
            'has_sufficient_sample': True,
        }
    return {
        'classification': 'performing_well',
        'classification_label': 'Performing well',
        'suggested_action': 'Try advanced questions or continue',
        'has_sufficient_sample': True,
    }


def get_topic_performance(user) -> dict:
    thresholds = get_analytics_thresholds()
    completed_statuses = [QuizAttempt.STATUS_SUBMITTED, QuizAttempt.STATUS_EXPIRED]

    answers = (
        AttemptAnswer.objects.filter(
            attempt__owner=user,
            attempt__status__in=completed_statuses,
        )
        .select_related('question', 'question__material', 'question__course', 'question__lesson')
    )

    stats = defaultdict(lambda: {
        'attempted': 0,
        'correct': 0,
        'materials': {},
        'courses': {},
    })

    for ans in answers:
        q = ans.question
        topic_name = (q.topic or 'General').strip()
        bucket = stats[topic_name]
        bucket['attempted'] += 1
        if ans.is_correct:
            bucket['correct'] += 1
        if q.material_id:
            bucket['materials'][q.material_id] = q.material.title
        if q.course_id:
            bucket['courses'][q.course_id] = {
                'id': q.course_id,
                'title': q.course.title,
                'lesson_id': q.lesson_id,
            }

    topics = []
    for topic_name, bucket in stats.items():
        attempted = bucket['attempted']
        correct = bucket['correct']
        incorrect = attempted - correct
        accuracy = round((correct / attempted) * 100, 2) if attempted > 0 else 0.0
        classification_info = classify_topic(accuracy, attempted, thresholds)
        materials_list = [
            {'id': m_id, 'title': m_title}
            for m_id, m_title in bucket['materials'].items()
        ]
        courses_list = list(bucket['courses'].values())
        topics.append({
            'topic': topic_name,
            'attempted_count': attempted,
            'correct_count': correct,
            'incorrect_count': incorrect,
            'accuracy': accuracy,
            'materials': materials_list,
            'courses': courses_list,
            **classification_info,
        })

    # Sort weak/needs_revision first, then needs_practice, then performing_well, then insufficient_data
    order_rank = {
        'needs_revision': 0,
        'needs_practice': 1,
        'performing_well': 2,
        'insufficient_data': 3,
    }
    topics.sort(key=lambda t: (order_rank.get(t['classification'], 9), t['accuracy'], -t['attempted_count']))

    return {
        'topics': topics,
        'thresholds': thresholds,
    }


def get_dashboard_overview(user) -> dict:
    from courses.services import get_overall_learning_progress
    from recommendations.models import StudyPlanItem

    completed_statuses = [QuizAttempt.STATUS_SUBMITTED, QuizAttempt.STATUS_EXPIRED]
    total_materials = Material.objects.filter(owner=user).count()
    processed_materials = Material.objects.filter(owner=user, processing_status=Material.STATUS_PROCESSED).count()
    total_quizzes = Quiz.objects.filter(owner=user).count()
    course_progress = get_overall_learning_progress(user)

    completed_attempts = (
        QuizAttempt.objects.filter(owner=user, status__in=completed_statuses)
        .select_related('quiz', 'quiz__material', 'quiz__course', 'quiz__module', 'quiz__lesson')
        .order_by('-submitted_at', '-started_at')
    )

    total_attempts = completed_attempts.count()
    if total_attempts > 0:
        avg_accuracy = round(
            sum(a.accuracy for a in completed_attempts) / total_attempts,
            2,
        )
    else:
        avg_accuracy = 0.0

    recent_attempts = [
        {
            'id': a.id,
            'quiz_id': a.quiz_id,
            'quiz_title': a.quiz.title,
            'material_title': a.quiz.source_title,
            'score': a.score,
            'total_marks': a.total_marks,
            'accuracy': a.accuracy,
            'status': a.status,
            'submitted_at': a.submitted_at,
        }
        for a in completed_attempts[:5]
    ]

    topic_data = get_topic_performance(user)
    topics_needing_attention = [
        t for t in topic_data['topics']
        if t['classification'] in ('needs_revision', 'needs_practice')
    ]

    pending_study_plan_count = StudyPlanItem.objects.filter(
        owner=user,
        status=StudyPlanItem.STATUS_PENDING,
    ).count()

    return {
        'total_materials': total_materials,
        'processed_materials': processed_materials,
        'total_quizzes_generated': total_quizzes,
        'total_quizzes_attempted': total_attempts,
        'average_accuracy': avg_accuracy,
        'enrolled_courses_count': course_progress['total_enrolled'],
        'completed_courses_count': course_progress['completed_courses'],
        'overall_course_progress': course_progress['overall_completion_percentage'],
        'recent_attempts': recent_attempts,
        'topics_needing_attention': topics_needing_attention,
        'pending_study_plan_count': pending_study_plan_count,
        'thresholds': topic_data['thresholds'],
    }
