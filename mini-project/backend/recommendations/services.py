from datetime import timedelta
from django.utils import timezone
from ai_engine.services import generate_ai_study_plan_tasks
from analytics.services import get_topic_performance
from courses.models import Course, LessonProgress
from materials.models import Material
from quizzes.models import QuizAttempt
from .models import StudyPlanItem


def calculate_study_streak(user) -> int:
    """Count consecutive active study days up to today/yesterday from quizzes, lessons, and tasks."""
    today = timezone.localdate()
    active_dates = set()

    completed_statuses = [QuizAttempt.STATUS_SUBMITTED, QuizAttempt.STATUS_EXPIRED]
    for dt in QuizAttempt.objects.filter(
        owner=user, status__in=completed_statuses
    ).values_list('submitted_at', 'started_at'):
        ts = dt[0] or dt[1]
        if ts:
            active_dates.add(timezone.localtime(ts).date())

    for dt in LessonProgress.objects.filter(
        student=user, is_completed=True
    ).values_list('completed_at', flat=True):
        if dt:
            active_dates.add(timezone.localtime(dt).date())

    for dt in StudyPlanItem.objects.filter(
        owner=user, status=StudyPlanItem.STATUS_COMPLETED, completed_at__isnull=False
    ).values_list('completed_at', flat=True):
        if dt:
            active_dates.add(timezone.localtime(dt).date())

    if not active_dates:
        return 0

    cursor = today if today in active_dates else (today - timedelta(days=1))
    if cursor not in active_dates:
        return 0

    streak = 0
    while cursor in active_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def _mastery_band(accuracy: float) -> tuple[str, str]:
    if accuracy < 60.0:
        return 'weak', 'Weak'
    if accuracy < 85.0:
        return 'improving', 'Improving'
    return 'mastered', 'Mastered'


def build_recommendations_for_user(user) -> dict:
    """
    Generate personalized topic recommendations, telemetry (focus_priority, study_streak),
    and full topic mastery cards grounded in quiz performance.
    """
    perf = get_topic_performance(user)
    topics = perf['topics']
    thresholds = perf['thresholds']

    recommendations = []
    low_sample_topics = []
    all_topics = []

    for item in topics:
        topic_name = item['topic']
        accuracy = item['accuracy']
        attempted = item['attempted_count']
        classification = item['classification']
        materials = item.get('materials', [])
        courses = item.get('courses', [])
        primary_material = materials[0] if materials else None
        primary_course = courses[0] if courses else None
        source_name = (
            primary_material['title']
            if primary_material
            else (primary_course['title'] if primary_course else None)
        )
        mat_label = f' in "{source_name}"' if source_name else ''

        mastery_band, mastery_label = _mastery_band(accuracy)

        if accuracy < 60:
            rec_text = (
                f'Revise core concepts for "{topic_name}"{mat_label}, review past answer explanations, '
                f'and retake a focused quiz.'
            )
            reason = (
                f'Accuracy is {accuracy}% across {attempted} attempted question(s) '
                f'(Suggested focus for this week).'
            )
            priority = 'high'
        elif accuracy < 85:
            rec_text = (
                f'Complete additional practice questions on "{topic_name}"{mat_label} '
                f'to push mastery above 85%.'
            )
            reason = f'Accuracy is {accuracy}% across {attempted} attempted question(s).'
            priority = 'medium'
        else:
            rec_text = (
                f'Great mastery on "{topic_name}"{mat_label}! Do a quick review or tackle harder questions.'
            )
            reason = f'Strong performance at {accuracy}% across {attempted} attempted question(s).'
            priority = 'low'

        all_topics.append({
            'topic': topic_name,
            'accuracy': accuracy,
            'attempted_count': attempted,
            'correct_count': item['correct_count'],
            'mastery_band': mastery_band,
            'mastery_label': mastery_label,
            'classification': classification,
            'classification_label': item['classification_label'],
            'priority': priority,
            'recommendation': rec_text,
            'reason': reason,
            'material': primary_material,
            'course': primary_course,
        })

        if not item['has_sufficient_sample']:
            low_sample_topics.append({
                'topic': topic_name,
                'attempted_count': attempted,
                'accuracy': accuracy,
                'min_required': thresholds['min_sample'],
                'message': (
                    f'Only {attempted} question(s) attempted in {topic_name}. '
                    f'Attempt at least {thresholds["min_sample"]} questions before classifying.'
                ),
            })
            continue

        recommendations.append({
            'topic': topic_name,
            'classification': classification,
            'classification_label': item['classification_label'],
            'mastery_band': mastery_band,
            'mastery_label': mastery_label,
            'priority': priority,
            'accuracy': accuracy,
            'attempted_count': attempted,
            'correct_count': item['correct_count'],
            'recommendation': rec_text,
            'reason': reason,
            'material': primary_material,
            'course': primary_course,
        })

    # Lowest-scoring topic across attempted quizzes first
    all_topics.sort(key=lambda t: (t['accuracy'], -t['attempted_count']))
    focus_priority = all_topics[0]['topic'] if all_topics else None

    return {
        'recommendations': recommendations,
        'low_sample_topics': low_sample_topics,
        'all_topics': all_topics,
        'focus_priority': focus_priority,
        'study_streak': calculate_study_streak(user),
        'thresholds': thresholds,
    }


def sync_study_plan_for_user(user) -> list[StudyPlanItem]:
    """
    Create pending StudyPlanItem records for classified topics that do not already have
    a pending plan item with the same classification.
    """
    rec_data = build_recommendations_for_user(user)
    today = timezone.localdate()

    existing_pending = {
        (item.topic.lower(), item.classification)
        for item in StudyPlanItem.objects.filter(owner=user, status=StudyPlanItem.STATUS_PENDING)
    }

    created_count = 0
    for rec in rec_data['recommendations']:
        key = (rec['topic'].lower(), rec['classification'])
        if key in existing_pending:
            continue

        mat_obj = None
        if rec['material']:
            mat_obj = Material.objects.filter(id=rec['material']['id'], owner=user).first()
        course_obj = None
        if rec['course']:
            course_obj = Course.objects.filter(id=rec['course']['id']).first()

        action_prefix = (
            'Practice quiz on' if rec['priority'] == 'high'
            else ('Practice' if rec['priority'] == 'medium' else 'Review')
        )
        StudyPlanItem.objects.create(
            owner=user,
            material=mat_obj,
            course=course_obj,
            title=f"{action_prefix} {rec['topic']}",
            topic=rec['topic'],
            tags=[rec['topic']],
            priority=rec['priority'],
            task_type=StudyPlanItem.TYPE_REVISION,
            estimated_minutes=20 if rec['priority'] == 'high' else 15,
            classification=rec['classification'],
            recommendation=rec['recommendation'],
            reason=rec['reason'],
            suggested_date=today + timedelta(days=min(created_count, 6)),
            status=StudyPlanItem.STATUS_PENDING,
        )
        existing_pending.add(key)
        created_count += 1

    return list(StudyPlanItem.objects.filter(owner=user).select_related('material', 'course'))


def generate_study_plan_for_user(user, allow_sample: bool = False) -> dict:
    """
    Inspect recent quiz attempts and weak topics, call AI plan generator, and replace
    stale auto-generated pending tasks (preserving personal custom & completed tasks).
    """
    perf = get_topic_performance(user)
    topics = perf['topics']
    today = timezone.localdate()

    if not topics and not allow_sample:
        return {
            'items': list(StudyPlanItem.objects.filter(owner=user).select_related('material', 'course')),
            'generated_count': 0,
            'used_fallback': False,
            'no_quiz_history': True,
        }

    completed_statuses = [QuizAttempt.STATUS_SUBMITTED, QuizAttempt.STATUS_EXPIRED]
    recent_attempts = [
        {
            'quiz_title': a.quiz.title,
            'accuracy': a.accuracy,
            'score': a.score,
            'total_marks': a.total_marks,
        }
        for a in QuizAttempt.objects.filter(owner=user, status__in=completed_statuses)
        .select_related('quiz')
        .order_by('-submitted_at', '-started_at')[:5]
    ]

    ai_res = generate_ai_study_plan_tasks(
        topic_performance=topics,
        recent_attempts=recent_attempts,
        sample_mode=(allow_sample and not topics),
    )

    topic_lookup = {t['topic'].lower(): t for t in topics}

    # Replace old pending non-personal revision tasks with freshly prioritized tasks
    StudyPlanItem.objects.filter(
        owner=user,
        status=StudyPlanItem.STATUS_PENDING,
        task_type=StudyPlanItem.TYPE_REVISION,
    ).delete()

    created_count = 0
    for idx, task in enumerate(ai_res['tasks']):
        matched_topic = topic_lookup.get(task['topic'].lower())
        mat_obj = None
        course_obj = None
        if matched_topic:
            if matched_topic.get('materials'):
                mat_obj = Material.objects.filter(id=matched_topic['materials'][0]['id'], owner=user).first()
            if matched_topic.get('courses'):
                course_obj = Course.objects.filter(id=matched_topic['courses'][0]['id']).first()

        StudyPlanItem.objects.create(
            owner=user,
            material=mat_obj,
            course=course_obj,
            title=task['title'],
            topic=task['topic'],
            tags=task.get('tags') or [task['topic']],
            priority=task.get('priority', 'medium'),
            task_type=StudyPlanItem.TYPE_REVISION,
            estimated_minutes=task.get('estimated_minutes', 20),
            classification=task.get('classification', 'needs_practice'),
            recommendation=task.get('recommendation', ''),
            reason=task.get('reason', ''),
            suggested_date=today + timedelta(days=min(idx, 6)),
            status=StudyPlanItem.STATUS_PENDING,
        )
        created_count += 1

    return {
        'items': list(StudyPlanItem.objects.filter(owner=user).select_related('material', 'course')),
        'generated_count': created_count,
        'used_fallback': ai_res['used_fallback'],
        'no_quiz_history': False,
    }
