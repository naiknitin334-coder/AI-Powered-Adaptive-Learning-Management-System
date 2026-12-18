import shutil
import tempfile
from unittest.mock import patch
import pymupdf
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import CustomUser
from materials.models import Material


def build_pdf_bytes(text=None, encrypt=False):
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    if encrypt:
        perm = int(pymupdf.PDF_PERM_ACCESSIBILITY)
        data = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw='owner123', user_pw='user123', permissions=perm)
    else:
        data = doc.tobytes()
    doc.close()
    return data


class MaterialTests(APITestCase):
    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.student_a = CustomUser.objects.create_user(
            email='a@example.com', password='Password123!', first_name='Alice', last_name='A'
        )
        self.student_b = CustomUser.objects.create_user(
            email='b@example.com', password='Password123!', first_name='Bob', last_name='B'
        )
        self.list_url = reverse('material-list-create')

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_upload_valid_pdf_and_extract_text(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.force_authenticate(user=self.student_a)
            pdf_bytes = build_pdf_bytes('TCP provides reliable, connection-oriented transport.')
            upload = SimpleUploadedFile('networks.pdf', pdf_bytes, content_type='application/pdf')

            res = self.client.post(self.list_url, {'file': upload, 'title': 'Computer Networks'}, format='multipart')
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
            self.assertEqual(res.data['processing_status'], Material.STATUS_PROCESSED)
            self.assertEqual(res.data['page_count'], 1)
            self.assertIn('TCP provides reliable', res.data['text_preview'])
            self.assertNotIn('file', res.data)  # Never expose server filesystem paths

    def test_upload_image_only_or_empty_pdf_marks_failed(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.force_authenticate(user=self.student_a)
            pdf_bytes = build_pdf_bytes(text=None)
            upload = SimpleUploadedFile('scanned.pdf', pdf_bytes, content_type='application/pdf')

            res = self.client.post(self.list_url, {'file': upload}, format='multipart')
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
            self.assertEqual(res.data['processing_status'], Material.STATUS_FAILED)
            self.assertTrue(len(res.data['error_message']) > 0)

    def test_upload_encrypted_pdf_marks_failed(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.force_authenticate(user=self.student_a)
            pdf_bytes = build_pdf_bytes('Secret text', encrypt=True)
            upload = SimpleUploadedFile('locked.pdf', pdf_bytes, content_type='application/pdf')

            res = self.client.post(self.list_url, {'file': upload}, format='multipart')
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
            self.assertEqual(res.data['processing_status'], Material.STATUS_FAILED)
            self.assertIn('encrypted', res.data['error_message'].lower())

    def test_reject_non_pdf_content_and_oversized_file(self):
        with override_settings(MEDIA_ROOT=self.temp_media, MAX_UPLOAD_SIZE_BYTES=1024, MAX_UPLOAD_SIZE_MB=1):
            self.client.force_authenticate(user=self.student_a)
            # Fake PDF header
            fake_pdf = SimpleUploadedFile('fake.pdf', b'Not actually a PDF', content_type='application/pdf')
            res_fake = self.client.post(self.list_url, {'file': fake_pdf}, format='multipart')
            self.assertEqual(res_fake.status_code, status.HTTP_400_BAD_REQUEST)

            # Oversized PDF
            big_pdf = SimpleUploadedFile('big.pdf', b'%PDF-' + b'0' * 2048, content_type='application/pdf')
            res_big = self.client.post(self.list_url, {'file': big_pdf}, format='multipart')
            self.assertEqual(res_big.status_code, status.HTTP_400_BAD_REQUEST)

    def test_ownership_isolation_between_students(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.force_authenticate(user=self.student_a)
            pdf_bytes = build_pdf_bytes('Private study notes')
            upload = SimpleUploadedFile('private.pdf', pdf_bytes, content_type='application/pdf')
            res = self.client.post(self.list_url, {'file': upload}, format='multipart')
            material_id = res.data['id']

            self.client.force_authenticate(user=self.student_b)
            list_b = self.client.get(self.list_url)
            self.assertEqual(len(list_b.data), 0)

            detail_url = reverse('material-detail', kwargs={'pk': material_id})
            detail_b = self.client.get(detail_url)
            self.assertEqual(detail_b.status_code, status.HTTP_403_FORBIDDEN)

            delete_b = self.client.delete(detail_url)
            self.assertEqual(delete_b.status_code, status.HTTP_403_FORBIDDEN)

            explain_url = reverse('material-explain', kwargs={'pk': material_id})
            explain_b = self.client.post(explain_url, {})
            self.assertEqual(explain_b.status_code, status.HTTP_403_FORBIDDEN)

            chat_url = reverse('material-chat', kwargs={'pk': material_id})
            chat_b = self.client.post(chat_url, {'message': 'Summarize this'})
            self.assertEqual(chat_b.status_code, status.HTTP_403_FORBIDDEN)

    def test_max_upload_size_is_1gb(self):
        self.assertEqual(settings.MAX_UPLOAD_SIZE_MB, 1024)
        self.assertEqual(settings.MAX_UPLOAD_SIZE_BYTES, 1024 * 1024 * 1024)

    @patch('materials.views.generate_material_study_notes')
    @patch('materials.views.chat_with_material_notes')
    def test_explain_and_chat_endpoints(self, mock_chat, mock_explain):
        mock_explain.return_value = {
            'explanation': '### Overview\nTCP provides reliable transport.',
            'used_fallback': False,
            'provider': 'gemini',
        }
        mock_chat.return_value = {
            'reply': 'TCP uses a three-way handshake to establish connections.',
            'used_fallback': False,
            'provider': 'gemini',
        }

        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.force_authenticate(user=self.student_a)
            pdf_bytes = build_pdf_bytes('Transport layer TCP three-way handshake and congestion control.')
            upload = SimpleUploadedFile('networks.pdf', pdf_bytes, content_type='application/pdf')
            res = self.client.post(self.list_url, {'file': upload, 'title': 'Computer Networks'}, format='multipart')
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
            material_id = res.data['id']

            explain_res = self.client.post('/api/materials/explain', {'material_id': material_id}, format='json')
            self.assertEqual(explain_res.status_code, status.HTTP_200_OK)
            self.assertFalse(explain_res.data['cached'])
            self.assertIn('Overview', explain_res.data['explanation'])

            # Second call should serve cached notes without invoking Gemini again
            cached_res = self.client.post(reverse('material-explain', kwargs={'pk': material_id}), {}, format='json')
            self.assertEqual(cached_res.status_code, status.HTTP_200_OK)
            self.assertTrue(cached_res.data['cached'])
            self.assertEqual(mock_explain.call_count, 1)

            chat_res = self.client.post(
                '/api/materials/chat',
                {
                    'material_id': material_id,
                    'message': 'How does TCP connect?',
                    'history': [{'role': 'user', 'content': 'Hi'}],
                },
                format='json',
            )
            self.assertEqual(chat_res.status_code, status.HTTP_200_OK)
            self.assertIn('three-way handshake', chat_res.data['reply'])
            self.assertEqual(mock_chat.call_count, 1)

    def test_explain_and_chat_reject_failed_material(self):
        with override_settings(MEDIA_ROOT=self.temp_media):
            self.client.force_authenticate(user=self.student_a)
            pdf_bytes = build_pdf_bytes(text=None)
            upload = SimpleUploadedFile('blank.pdf', pdf_bytes, content_type='application/pdf')
            res = self.client.post(self.list_url, {'file': upload}, format='multipart')
            material_id = res.data['id']

            explain_res = self.client.post(reverse('material-explain', kwargs={'pk': material_id}), {}, format='json')
            self.assertEqual(explain_res.status_code, status.HTTP_400_BAD_REQUEST)

            chat_res = self.client.post(
                reverse('material-chat', kwargs={'pk': material_id}),
                {'message': 'Explain this'},
                format='json',
            )
            self.assertEqual(chat_res.status_code, status.HTTP_400_BAD_REQUEST)
