from unittest.mock import MagicMock, patch
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from courses.models import (
    Course,
    CourseEnrollment,
    Enrollment,
    Lesson,
    Module,
)


class InteractiveCoursesTests(APITestCase):
    def setUp(self):
        self.student_a = CustomUser.objects.create_user(
            email='learner_a@example.com', password='Password123!', first_name='Alice', last_name='A'
        )
        self.student_b = CustomUser.objects.create_user(
            email='learner_b@example.com', password='Password123!', first_name='Bob', last_name='B'
        )
        self.course = Course.objects.create(
            title='Deep Dive Python',
            slug='deep-dive-python',
            description='Learn Python internals and design.',
            category='Programming',
            difficulty=Course.DIFFICULTY_BEGINNER,
            learning_objectives=['Understand Python objects'],
            prerequisites=['None'],
            estimated_duration='2 hours',
            is_published=True,
        )
        self.unpublished_course = Course.objects.create(
            title='Draft Secret Course',
            slug='draft-secret-course',
            description='Unpublished draft.',
            category='Programming',
            difficulty=Course.DIFFICULTY_ADVANCED,
            is_published=False,
        )
        self.module = Module.objects.create(
            course=self.course,
            title='Module 1: Core Basics',
            description='Core module',
            order=1,
        )
        self.lesson1 = Lesson.objects.create(
            module=self.module,
            title='Lesson 1: Data Model',
            description='Everything is an object.',
            content='Python represents all values as objects with identity, type, and value.',
            duration=15,
            order=1,
        )
        self.lesson2 = Lesson.objects.create(
            module=self.module,
            title='Lesson 2: Decorators',
            description='Functions wrapping functions.',
            content='Decorators wrap callables to extend behavior without modifying source code.',
            duration=20,
            order=2,
        )

    def test_browse_search_filter_and_hide_unpublished_courses(self):
        self.client.force_authenticate(user=self.student_a)
        url = reverse('lms-course-list')
        res = self.client.get(url)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        titles = [c['title'] for c in res.data['results']]
        self.assertIn('Deep Dive Python', titles)
        self.assertNotIn('Draft Secret Course', titles)

        # Search & filter
        search_res = self.client.get(url, {'q': 'internals', 'difficulty': 'beginner', 'category': 'Programming'})
        self.assertEqual(search_res.status_code, status.HTTP_200_OK)
        self.assertEqual(search_res.data['count'], 1)

        # Course details do not expose restricted lesson content before enrollment
        detail_res = self.client.get(reverse('lms-course-detail', kwargs={'pk': self.course.id}))
        self.assertEqual(detail_res.status_code, status.HTTP_200_OK)
        self.assertFalse(detail_res.data['is_enrolled'])
        lesson_preview = detail_res.data['curriculum'][0]['lessons'][0]
        self.assertNotIn('content', lesson_preview)

        # Unpublished course returns 404
        unpub_res = self.client.get(reverse('lms-course-detail', kwargs={'pk': self.unpublished_course.id}))
        self.assertEqual(unpub_res.status_code, status.HTTP_404_NOT_FOUND)

    def test_enrollment_duplicate_prevention_and_lesson_permission(self):
        self.client.force_authenticate(user=self.student_a)
        lesson_url = reverse('lms-lesson-detail', kwargs={'pk': self.lesson1.id})

        # Unenrolled student gets 403 on private lesson content
        self.assertEqual(self.client.get(lesson_url).status_code, status.HTTP_403_FORBIDDEN)

        # Enroll
        enroll_url = reverse('lms-course-enroll', kwargs={'pk': self.course.id})
        res = self.client.post(enroll_url, {}, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

        # Duplicate enrollment rejected
        dup_res = self.client.post(enroll_url, {}, format='json')
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Enrolled student can read lesson
        ok_res = self.client.get(lesson_url)
        self.assertEqual(ok_res.status_code, status.HTTP_200_OK)
        self.assertIn('Python represents all values', ok_res.data['content'])

        # Student B (unenrolled) still gets 403
        self.client.force_authenticate(user=self.student_b)
        self.assertEqual(self.client.get(lesson_url).status_code, status.HTTP_403_FORBIDDEN)

    def test_progress_bookmarks_and_resume_last_lesson(self):
        self.client.force_authenticate(user=self.student_a)
        self.client.post(reverse('lms-course-enroll', kwargs={'pk': self.course.id}), {}, format='json')

        # Visit lesson 2 first -> recorded as last accessed
        self.client.get(reverse('lms-lesson-detail', kwargs={'pk': self.lesson2.id}))

        # Complete lesson 1 -> 50% progress
        comp_url = reverse('lms-lesson-complete', kwargs={'pk': self.lesson1.id})
        comp1 = self.client.post(comp_url, {'completed': True}, format='json')
        self.assertEqual(comp1.status_code, status.HTTP_200_OK)
        self.assertEqual(comp1.data['course_progress']['completed_lessons'], 1)
        self.assertEqual(comp1.data['course_progress']['total_lessons'], 2)
        self.assertEqual(comp1.data['course_progress']['completion_percentage'], 50.0)
        self.assertEqual(comp1.data['course_progress']['status'], Enrollment.STATUS_IN_PROGRESS)

        # Duplicate completion call does not inflate counts
        comp1_dup = self.client.post(comp_url, {'completed': True}, format='json')
        self.assertEqual(comp1_dup.data['course_progress']['completed_lessons'], 1)

        # Bookmark lesson 2
        bm_url = reverse('lms-lesson-bookmark', kwargs={'pk': self.lesson2.id})
        bm_on = self.client.post(bm_url, {}, format='json')
        self.assertEqual(bm_on.status_code, status.HTTP_201_CREATED)
        self.assertTrue(bm_on.data['bookmarked'])

        bookmarks = self.client.get(reverse('lms-my-bookmarks'))
        self.assertEqual(len(bookmarks.data), 1)
        self.assertEqual(bookmarks.data[0]['lesson_id'], self.lesson2.id)

        # Resume points to uncompleted lesson 2
        my_courses = self.client.get(reverse('lms-my-courses'))
        self.assertEqual(my_courses.status_code, status.HTTP_200_OK)
        self.assertEqual(my_courses.data[0]['resume_lesson_id'], self.lesson2.id)

        # Complete lesson 2 -> 100% completed
        comp2 = self.client.post(reverse('lms-lesson-complete', kwargs={'pk': self.lesson2.id}), {}, format='json')
        self.assertEqual(comp2.data['course_progress']['completion_percentage'], 100.0)
        self.assertEqual(comp2.data['course_progress']['status'], Enrollment.STATUS_COMPLETED)

        # Overall learning progress endpoint
        overall = self.client.get(reverse('lms-my-learning-progress'))
        self.assertEqual(overall.status_code, status.HTTP_200_OK)
        self.assertEqual(overall.data['completed_courses'], 1)
        self.assertEqual(overall.data['total_lessons_completed'], 2)

    def test_lesson_ai_assistant_and_quiz_generation_reuse_quiz_engine(self):
        self.client.force_authenticate(user=self.student_a)
        self.client.post(reverse('lms-course-enroll', kwargs={'pk': self.course.id}), {}, format='json')

        # AI Assistant
        assist_url = reverse('lms-lesson-assistant', kwargs={'pk': self.lesson1.id})
        with patch(
            'courses.views.ask_lesson_assistant',
            return_value={'reply': 'Simple explanation of Python objects.', 'used_fallback': False, 'provider': 'gemini:test'},
        ) as mock_assist:
            ares = self.client.post(assist_url, {'action': 'explain_simple'}, format='json')
        self.assertEqual(ares.status_code, status.HTTP_200_OK)
        self.assertIn('Simple explanation', ares.data['reply'])
        mock_assist.assert_called_once()

        # Generate quiz from lesson using existing quiz engine
        mock_gen = MagicMock()
        mock_gen.generate_questions.return_value = {
            'questions': [
                {
                    'question': f'Python object question {i}?',
                    'options': {'A': 'A', 'B': 'B', 'C': 'C', 'D': 'D'},
                    'correct_option': 'A',
                    'explanation': 'Because objects.',
                    'topic': 'Python Data Model',
                    'difficulty': 'easy',
                }
                for i in range(5)
            ],
            'used_fallback': False,
            'provider': 'gemini:test',
        }
        gen_url = reverse('lms-lesson-generate-quiz', kwargs={'pk': self.lesson1.id})
        with patch('courses.views.get_question_generator', return_value=mock_gen):
            qres = self.client.post(gen_url, {'question_count': 5, 'difficulty': 'easy'}, format='json')

        self.assertEqual(qres.status_code, status.HTTP_201_CREATED)
        self.assertEqual(qres.data['lesson'], self.lesson1.id)
        self.assertEqual(qres.data['course'], self.course.id)
        for q in qres.data['questions']:
            self.assertNotIn('correct_option', q)
            self.assertNotIn('explanation', q)

        # Verify it integrates seamlessly with existing /quizzes/{id}/start/ & submit
        quiz_id = qres.data['id']
        start_res = self.client.post(reverse('quiz-start', kwargs={'pk': quiz_id}), {}, format='json')
        self.assertEqual(start_res.status_code, status.HTTP_201_CREATED)
        attempt_id = start_res.data['id']
        answers = {str(q['id']): 'A' for q in start_res.data['questions']}
        sub_res = self.client.post(reverse('attempt-submit', kwargs={'pk': attempt_id}), {'answers': answers}, format='json')
        self.assertEqual(sub_res.status_code, status.HTTP_200_OK)
        self.assertEqual(sub_res.data['accuracy'], 100.0)

    def test_course_bookmarks_and_generate_ai_course(self):
        self.client.force_authenticate(user=self.student_a)

        # Toggle course bookmark on & verify list
        bm_url = reverse('lms-course-bookmark', kwargs={'pk': self.course.id})
        bm_on = self.client.post(bm_url, {}, format='json')
        self.assertEqual(bm_on.status_code, status.HTTP_201_CREATED)
        self.assertTrue(bm_on.data['bookmarked'])

        bm_list = self.client.get(reverse('lms-course-bookmarks'))
        self.assertEqual(bm_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(bm_list.data), 1)
        self.assertTrue(bm_list.data[0]['is_bookmarked'])

        # Generate AI Course & auto-enroll
        mock_outline = {
            'course': {
                'title': 'Distributed Systems Architecture',
                'description': 'Learn consensus, replication, and partitioning.',
                'category': 'Programming',
                'difficulty': 'intermediate',
                'estimated_duration': '4 hours',
                'learning_objectives': ['Understand Raft consensus'],
                'prerequisites': ['Basic networking'],
                'modules': [
                    {
                        'title': 'Module 1: Consensus',
                        'description': 'Leader election and log replication',
                        'lessons': [
                            {'title': 'Raft Basics', 'description': 'Intro', 'duration': 15, 'content': 'Raft content.'},
                            {'title': 'Safety Guarantees', 'description': 'Safety', 'duration': 20, 'content': 'Safety content.'},
                        ],
                    }
                ],
            },
            'used_fallback': False,
            'provider': 'gemini:test',
        }
        with patch('courses.views.generate_ai_course_outline', return_value=mock_outline):
            gen_res = self.client.post(
                reverse('lms-course-generate'),
                {'topic': 'Distributed Systems', 'category': 'Programming', 'difficulty': 'intermediate'},
                format='json',
            )
        self.assertEqual(gen_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(gen_res.data['title'], 'Distributed Systems Architecture')
        self.assertTrue(gen_res.data['is_enrolled'])
        self.assertEqual(gen_res.data['lesson_count'], 2)

        # Verify course appears in My Courses & Learning Progress includes module_milestones
        my_res = self.client.get(reverse('lms-my-courses'))
        self.assertEqual(my_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(my_res.data), 1)

        prog_res = self.client.get(reverse('lms-my-learning-progress'))
        self.assertEqual(prog_res.status_code, status.HTTP_200_OK)
        self.assertIn('module_milestones', prog_res.data['courses'][0])


class ExternalCourseEnrollmentTests(APITestCase):
    def setUp(self):
        self.student_a = CustomUser.objects.create_user(
            email='ext_a@example.com', password='Password123!', first_name='Ext', last_name='A'
        )
        self.enroll_url = reverse('course-enrollment-list-create')

    def test_custom_platform_enrollment_preserved(self):
        self.client.force_authenticate(user=self.student_a)
        res = self.client.post(
            self.enroll_url,
            {
                'title': 'System Design',
                'platform': 'YouTube',
                'course_url': 'https://www.youtube.com/watch?v=example',
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(CourseEnrollment.objects.count(), 1)
