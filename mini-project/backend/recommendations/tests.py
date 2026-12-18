import shutil
import tempfile
from unittest.mock import MagicMock, patch
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from materials.models import Material
from quizzes.models import AttemptAnswer, Question, Quiz, QuizAttempt, QuizQuestion
from recommendations.models import StudyPlanItem


class RecommendationTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.temp_media = tempfile.mkdtemp()
        self.student_a = CustomUser.objects.create_user(
            email='reca@example.com', password='Password123!', first_name='Rec', last_name='A'
        )
        self.student_b = CustomUser.objects.create_user(
            email='recb@example.com', password='Password123!', first_name='Rec', last_name='B'
        )
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.material = Material.objects.create(
                owner=self.student_a,
                title='DBMS Notes',
                original_filename='dbms.pdf',
                file=SimpleUploadedFile('dbms.pdf', b'%PDF-1.4 dbms', content_type='application/pdf'),
                processing_status=Material.STATUS_PROCESSED,
                extracted_text='Normalization and Transactions.',
            )
        quiz = Quiz.objects.create(owner=self.student_a, material=self.material, title='DBMS Quiz', question_count=5)
        attempt = QuizAttempt.objects.create(
            owner=self.student_a, quiz=quiz, status=QuizAttempt.STATUS_SUBMITTED, score=1, total_marks=5, accuracy=20.0
        )
        # 3 questions in Normalization (0/3 -> needs_revision)
        for i in range(3):
            q = Question.objects.create(
                owner=self.student_a,
                material=self.material,
                question_text=f'Norm Q{i}',
                option_a='A', option_b='B', option_c='C', option_d='D',
                correct_option='A', explanation='Exp', topic='Normalization', difficulty='medium',
            )
            QuizQuestion.objects.create(quiz=quiz, question=q, position=i + 1)
            AttemptAnswer.objects.create(attempt=attempt, question=q, selected_option='B', is_correct=False)

        # 2 questions in Indexing (0/2 -> insufficient sample)
        for i in range(2):
            q = Question.objects.create(
                owner=self.student_a,
                material=self.material,
                question_text=f'Index Q{i}',
                option_a='A', option_b='B', option_c='C', option_d='D',
                correct_option='A', explanation='Exp', topic='Indexing', difficulty='easy',
            )
            QuizQuestion.objects.create(quiz=quiz, question=q, position=i + 4)
            AttemptAnswer.objects.create(attempt=attempt, question=q, selected_option='B', is_correct=False)

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_recommendations_and_study_plan_lifecycle(self):
        self.client.force_authenticate(user=self.student_a)

        rec_res = self.client.get(reverse('recommendations-list'))
        self.assertEqual(rec_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(rec_res.data['recommendations']), 1)
        self.assertEqual(rec_res.data['recommendations'][0]['topic'], 'Normalization')
        self.assertEqual(rec_res.data['recommendations'][0]['classification'], 'needs_revision')
        self.assertEqual(rec_res.data['recommendations'][0]['material']['id'], self.material.id)
        self.assertEqual(len(rec_res.data['low_sample_topics']), 1)
        self.assertEqual(rec_res.data['low_sample_topics'][0]['topic'], 'Indexing')

        plan_res = self.client.get(reverse('study-plan-list'))
        self.assertEqual(plan_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(plan_res.data), 1)
        item_id = plan_res.data[0]['id']
        self.assertEqual(plan_res.data[0]['status'], StudyPlanItem.STATUS_PENDING)

        # Complete the study plan item
        patch_url = reverse('study-plan-detail', kwargs={'pk': item_id})
        patch_res = self.client.patch(patch_url, {'status': StudyPlanItem.STATUS_COMPLETED}, format='json')
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data['status'], StudyPlanItem.STATUS_COMPLETED)

        # Student B cannot modify Student A's study plan item
        self.client.force_authenticate(user=self.student_b)
        forb_res = self.client.patch(patch_url, {'status': StudyPlanItem.STATUS_PENDING}, format='json')
        self.assertEqual(forb_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_custom_task_ai_generate_dashboard_sync_and_practice_topic(self):
        self.client.force_authenticate(user=self.student_a)

        # Telemetry in recommendations
        rec_res = self.client.get(reverse('recommendations-list'))
        self.assertEqual(rec_res.status_code, status.HTTP_200_OK)
        self.assertIn('all_topics', rec_res.data)
        self.assertEqual(rec_res.data['focus_priority'], 'Normalization')
        self.assertGreaterEqual(rec_res.data['study_streak'], 1)

        # Create custom task & verify Dashboard pending count updates
        custom_res = self.client.post(
            reverse('study-plan-list'),
            {
                'title': 'Review exam feedback on Process Models',
                'topic': 'Process Models',
                'tags': ['Agile', 'Process Models'],
                'priority': 'high',
                'estimated_minutes': 20,
            },
            format='json',
        )
        self.assertEqual(custom_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(custom_res.data['task_type'], 'personal')
        custom_id = custom_res.data['id']

        ov_before = self.client.get(reverse('analytics-overview'))
        self.assertEqual(ov_before.data['pending_study_plan_count'], 1)

        # Toggle completed -> sets completed_at and decrements dashboard pending count
        done_res = self.client.patch(
            reverse('study-plan-detail', kwargs={'pk': custom_id}),
            {'status': StudyPlanItem.STATUS_COMPLETED},
            format='json',
        )
        self.assertEqual(done_res.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(done_res.data['completed_at'])

        ov_after = self.client.get(reverse('analytics-overview'))
        self.assertEqual(ov_after.data['pending_study_plan_count'], 0)

        # Generate refreshed weekly plan (via /api/study-plan/generate alias, mocking Gemini for fast deterministic unit test)
        with patch(
            'recommendations.services.generate_ai_study_plan_tasks',
            return_value={
                'tasks': [
                    {
                        'title': 'Review Normalization & Practice Quiz',
                        'topic': 'Normalization',
                        'tags': ['Normalization', 'DBMS'],
                        'priority': 'high',
                        'task_type': 'revision',
                        'estimated_minutes': 20,
                        'classification': 'needs_revision',
                        'recommendation': 'Revise normal forms.',
                        'reason': '0% accuracy across 3 questions.',
                    }
                ],
                'used_fallback': False,
                'provider': 'gemini:test',
            },
        ):
            gen_res = self.client.post('/api/study-plan/generate', {}, format='json')
        self.assertEqual(gen_res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(gen_res.data['generated_count'], 1)

        # Practice topic endpoint launches a real targeted quiz
        mock_gen = MagicMock()
        mock_gen.generate_questions.return_value = {
            'questions': [
                {
                    'question': f'Normalization question {i}?',
                    'options': {'A': '1NF', 'B': '2NF', 'C': '3NF', 'D': 'BCNF'},
                    'correct_option': 'C',
                    'explanation': '3NF removes transitive dependencies.',
                    'topic': 'Normalization',
                    'difficulty': 'medium',
                }
                for i in range(5)
            ],
            'used_fallback': False,
            'provider': 'gemini:test',
        }
        with patch('recommendations.views.get_question_generator', return_value=mock_gen):
            prac_res = self.client.post(
                reverse('study-plan-practice-topic'),
                {'topic': 'Normalization', 'material_id': self.material.id},
                format='json',
            )
        self.assertEqual(prac_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(prac_res.data['question_count'], 5)
        self.assertEqual(prac_res.data['quizId'], prac_res.data['id'])

        # Topic-only quiz generation via POST /api/quizzes/generate without materialId or courseId
        with patch(
            'quizzes.views.generate_topic_questions',
            return_value={
                'questions': [
                    {
                        'question': f'Spiral Model question {i}?',
                        'options': {'A': 'Risk analysis', 'B': 'No planning', 'C': 'Single phase', 'D': 'None'},
                        'correct_option': 'A',
                        'explanation': 'Boehm Spiral Model emphasizes risk analysis in each iteration.',
                        'topic': 'Boehm Spiral Model',
                        'difficulty': 'medium',
                    }
                    for i in range(5)
                ],
                'used_fallback': False,
                'provider': 'gemini:test',
            },
        ):
            topic_quiz_res = self.client.post(
                '/api/quizzes/generate',
                {'topic': 'Boehm Spiral Model', 'numQuestions': 5, 'difficulty': 'Medium'},
                format='json',
            )
        self.assertEqual(topic_quiz_res.status_code, status.HTTP_201_CREATED)
        self.assertIn('quizId', topic_quiz_res.data)
        self.assertEqual(topic_quiz_res.data['question_count'], 5)

        # Study plan topic explanation endpoint (POST /api/study-plan/explain)
        with patch(
            'recommendations.views.explain_study_plan_topic',
            return_value={
                'explanation': '### Overview\nUML Use Case Diagram models actors and system interactions.',
                'used_fallback': False,
                'provider': 'gemini:test',
            },
        ):
            exp_res = self.client.post(
                '/api/study-plan/explain',
                {'title': 'Practice UML Use Case Diagram sketching', 'tags': ['UML', 'Design']},
                format='json',
            )
        self.assertEqual(exp_res.status_code, status.HTTP_200_OK)
        self.assertIn('UML Use Case Diagram', exp_res.data['explanation'])
