import shutil
import tempfile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from materials.models import Material
from quizzes.models import AttemptAnswer, Question, Quiz, QuizAttempt, QuizQuestion


class AnalyticsTests(APITestCase):
    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.student = CustomUser.objects.create_user(
            email='ana@example.com', password='Password123!', first_name='Ana', last_name='Lytics'
        )
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.material = Material.objects.create(
                owner=self.student,
                title='OS Notes',
                original_filename='os.pdf',
                file=SimpleUploadedFile('os.pdf', b'%PDF-1.4 sample', content_type='application/pdf'),
                processing_status=Material.STATUS_PROCESSED,
                extracted_text='OS Scheduling and Memory Management.',
            )

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_empty_analytics(self):
        self.client.force_authenticate(user=self.student)
        overview = self.client.get(reverse('analytics-overview'))
        self.assertEqual(overview.status_code, status.HTTP_200_OK)
        self.assertEqual(overview.data['total_quizzes_attempted'], 0)
        self.assertEqual(overview.data['average_accuracy'], 0.0)

        topics = self.client.get(reverse('analytics-topics'))
        self.assertEqual(topics.status_code, status.HTTP_200_OK)
        self.assertEqual(topics.data['topics'], [])

    def test_topic_classification_and_minimum_sample_size(self):
        quiz = Quiz.objects.create(
            owner=self.student,
            material=self.material,
            title='OS Quiz',
            question_count=8,
            duration_seconds=600,
        )
        attempt = QuizAttempt.objects.create(
            owner=self.student,
            quiz=quiz,
            status=QuizAttempt.STATUS_SUBMITTED,
            score=4,
            total_marks=8,
            correct_count=4,
            incorrect_count=4,
            accuracy=50.0,
        )

        def add_answers(topic, correct_flags):
            for idx, is_ok in enumerate(correct_flags):
                q = Question.objects.create(
                    owner=self.student,
                    material=self.material,
                    question_text=f'{topic} Q{idx}',
                    option_a='A',
                    option_b='B',
                    option_c='C',
                    option_d='D',
                    correct_option='A',
                    explanation='Because A.',
                    topic=topic,
                    difficulty='medium',
                )
                QuizQuestion.objects.create(quiz=quiz, question=q, position=quiz.quiz_questions.count() + 1)
                AttemptAnswer.objects.create(
                    attempt=attempt,
                    question=q,
                    selected_option='A' if is_ok else 'B',
                    is_correct=is_ok,
                )

        # Weak: 1/3 = 33.33% -> needs_revision
        add_answers('Deadlocks', [True, False, False])
        # Practice: 2/3 = 66.67% -> needs_practice
        add_answers('Paging', [True, True, False])
        # Strong: 3/3 = 100% -> performing_well
        add_answers('Threads', [True, True, True])
        # Low sample: 0/2 = 0% -> insufficient_data (NOT weak!)
        add_answers('File Systems', [False, False])

        self.client.force_authenticate(user=self.student)
        res = self.client.get(reverse('analytics-topics'))
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        by_topic = {t['topic']: t for t in res.data['topics']}

        self.assertEqual(by_topic['Deadlocks']['classification'], 'needs_revision')
        self.assertEqual(by_topic['Paging']['classification'], 'needs_practice')
        self.assertEqual(by_topic['Threads']['classification'], 'performing_well')
        self.assertEqual(by_topic['File Systems']['classification'], 'insufficient_data')
        self.assertFalse(by_topic['File Systems']['has_sufficient_sample'])
