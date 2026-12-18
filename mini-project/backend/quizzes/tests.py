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
from quizzes.models import QuizAttempt


SAMPLE_QUESTIONS = [
    {
        'question': f'Sample question {i}?',
        'options': {'A': 'Opt A', 'B': 'Opt B', 'C': 'Opt C', 'D': 'Opt D'},
        'correct_option': 'B',
        'explanation': f'Explanation for question {i}.',
        'topic': 'Transport Layer' if i <= 3 else 'Network Layer',
        'difficulty': 'easy',
    }
    for i in range(1, 6)
]


class QuizFlowTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.temp_media = tempfile.mkdtemp()
        self.student_a = CustomUser.objects.create_user(
            email='student_a@example.com', password='Password123!', first_name='Alice', last_name='A'
        )
        self.student_b = CustomUser.objects.create_user(
            email='student_b@example.com', password='Password123!', first_name='Bob', last_name='B'
        )
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.material = Material.objects.create(
                owner=self.student_a,
                title='Networks',
                original_filename='networks.pdf',
                file=SimpleUploadedFile('networks.pdf', b'%PDF-1.4 sample', content_type='application/pdf'),
                page_count=2,
                extracted_text='TCP provides reliable transport. IP handles packet routing.',
                processing_status=Material.STATUS_PROCESSED,
            )
            self.failed_material = Material.objects.create(
                owner=self.student_a,
                title='Broken',
                original_filename='broken.pdf',
                file=SimpleUploadedFile('broken.pdf', b'%PDF-1.4 broken', content_type='application/pdf'),
                processing_status=Material.STATUS_FAILED,
                error_message='No text found.',
            )

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_generate_quiz_hides_answers_and_scores_attempt(self):
        self.client.force_authenticate(user=self.student_a)
        mock_gen = MagicMock()
        mock_gen.generate_questions.return_value = {
            'questions': SAMPLE_QUESTIONS,
            'used_fallback': False,
            'provider': 'gemini:test',
        }

        gen_url = reverse('material-generate-quiz', kwargs={'pk': self.material.id})
        with patch('materials.views.get_question_generator', return_value=mock_gen):
            res = self.client.post(gen_url, {'question_count': 5, 'difficulty': 'easy'}, format='json')

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        quiz_id = res.data['id']
        self.assertEqual(len(res.data['questions']), 5)
        for q in res.data['questions']:
            self.assertNotIn('correct_option', q)
            self.assertNotIn('explanation', q)

        # Start quiz attempt (answers still hidden)
        start_url = reverse('quiz-start', kwargs={'pk': quiz_id})
        start_res = self.client.post(start_url, {}, format='json')
        self.assertEqual(start_res.status_code, status.HTTP_201_CREATED)
        attempt_id = start_res.data['id']
        self.assertIsNone(start_res.data['review'])

        # GET attempt mid-quiz also hides review/answers
        attempt_url = reverse('attempt-detail', kwargs={'pk': attempt_id})
        mid_res = self.client.get(attempt_url)
        self.assertEqual(mid_res.status_code, status.HTTP_200_OK)
        self.assertIsNone(mid_res.data['review'])

        # Submit answers: 3 correct ('B'), 1 wrong ('A'), 1 unanswered
        q_ids = [q['id'] for q in start_res.data['questions']]
        answers = {
            str(q_ids[0]): 'B',
            str(q_ids[1]): 'B',
            str(q_ids[2]): 'B',
            str(q_ids[3]): 'A',
        }
        submit_url = reverse('attempt-submit', kwargs={'pk': attempt_id})
        sub_res = self.client.post(submit_url, {'answers': answers}, format='json')
        self.assertEqual(sub_res.status_code, status.HTTP_200_OK)
        self.assertEqual(sub_res.data['status'], QuizAttempt.STATUS_SUBMITTED)
        self.assertEqual(sub_res.data['score'], 3)
        self.assertEqual(sub_res.data['total_marks'], 5)
        self.assertEqual(sub_res.data['correct_count'], 3)
        self.assertEqual(sub_res.data['incorrect_count'], 1)
        self.assertEqual(sub_res.data['unanswered_count'], 1)
        self.assertEqual(sub_res.data['accuracy'], 60.0)
        self.assertIsNotNone(sub_res.data['review'])
        self.assertEqual(sub_res.data['review'][0]['correct_option'], 'B')

        # Duplicate submission rejected
        dup_res = self.client.post(submit_url, {'answers': answers}, format='json')
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

        # Student B cannot access quiz or attempt
        self.client.force_authenticate(user=self.student_b)
        self.assertEqual(self.client.get(reverse('quiz-detail', kwargs={'pk': quiz_id})).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.get(attempt_url).status_code, status.HTTP_403_FORBIDDEN)

    def test_cannot_generate_quiz_from_failed_material(self):
        self.client.force_authenticate(user=self.student_a)
        gen_url = reverse('material-generate-quiz', kwargs={'pk': self.failed_material.id})
        res = self.client.post(gen_url, {'question_count': 5, 'difficulty': 'easy'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_certificate_generation_and_pdf_download_based_on_name_and_percentage(self):
        self.client.force_authenticate(user=self.student_a)
        mock_gen = MagicMock()
        mock_gen.generate_questions.return_value = {
            'questions': SAMPLE_QUESTIONS,
            'used_fallback': False,
            'provider': 'gemini:test',
        }
        gen_url = reverse('material-generate-quiz', kwargs={'pk': self.material.id})
        with patch('materials.views.get_question_generator', return_value=mock_gen):
            quiz_res = self.client.post(gen_url, {'question_count': 5, 'difficulty': 'easy'}, format='json')
        quiz_id = quiz_res.data['id']

        # Attempt 1: 1/5 = 20% -> below 50% threshold -> NO certificate
        start_low = self.client.post(reverse('quiz-start', kwargs={'pk': quiz_id}), {}, format='json')
        low_id = start_low.data['id']
        q_ids = [q['id'] for q in start_low.data['questions']]
        low_sub = self.client.post(
            reverse('attempt-submit', kwargs={'pk': low_id}),
            {'answers': {str(q_ids[0]): 'B'}},
            format='json',
        )
        self.assertEqual(low_sub.data['accuracy'], 20.0)
        self.assertIsNone(low_sub.data['certificate'])
        low_cert = self.client.get(reverse('attempt-certificate', kwargs={'pk': low_id}))
        self.assertEqual(low_cert.status_code, status.HTTP_200_OK)
        self.assertFalse(low_cert.data['eligible'])
        low_dl = self.client.get(reverse('attempt-certificate-download', kwargs={'pk': low_id}))
        self.assertEqual(low_dl.status_code, status.HTTP_400_BAD_REQUEST)

        # Attempt 2: 5/5 = 100% -> Excellence certificate with user's full name and PDF download
        start_high = self.client.post(reverse('quiz-start', kwargs={'pk': quiz_id}), {'force_new': True}, format='json')
        high_id = start_high.data['id']
        all_correct = {str(qid): 'B' for qid in q_ids}
        high_sub = self.client.post(
            reverse('attempt-submit', kwargs={'pk': high_id}),
            {'answers': all_correct},
            format='json',
        )
        self.assertEqual(high_sub.data['accuracy'], 100.0)
        cert = high_sub.data['certificate']
        self.assertIsNotNone(cert)
        self.assertEqual(cert['recipient_name'], 'Alice A')
        self.assertEqual(cert['percentage'], 100.0)
        self.assertIn('Excellence', cert['grade_label'])

        # Download PDF certificate
        dl_res = self.client.get(reverse('attempt-certificate-download', kwargs={'pk': high_id}))
        self.assertEqual(dl_res.status_code, status.HTTP_200_OK)
        self.assertEqual(dl_res['Content-Type'], 'application/pdf')
        self.assertTrue(dl_res.content.startswith(b'%PDF-'))

        # List certificates
        list_res = self.client.get(reverse('certificate-list'))
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_res.data), 1)

        # Student B cannot download Student A's certificate
        self.client.force_authenticate(user=self.student_b)
        forb = self.client.get(reverse('attempt-certificate-download', kwargs={'pk': high_id}))
        self.assertEqual(forb.status_code, status.HTTP_403_FORBIDDEN)
