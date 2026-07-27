from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from courses.models import Category, Course, Lesson, Module
from enrollments.models import Enrollment, LessonCompletion


class LearningFlowTests(TestCase):
    def setUp(self):
        self.instructor = User.objects.create_user(username='teacher', password='pass', role='instructor')
        self.student = User.objects.create_user(username='learner', password='pass', role='student')
        category = Category.objects.create(name='Technology', slug='technology')
        self.course = Course.objects.create(
            title='Django Basics', slug='django-basics', description='A course',
            price=0, category=category, instructor=self.instructor, published=True,
        )
        module = Module.objects.create(course=self.course, title='Start', order=1)
        self.lesson = Lesson.objects.create(module=module, title='Welcome', content='Hello', order=1)

    def test_student_can_enroll_complete_and_download_certificate(self):
        self.client.login(username='learner', password='pass')
        response = self.client.post(reverse('enrollments:enroll', args=[self.course.slug]))
        self.assertRedirects(response, self.course.get_absolute_url())
        enrollment = Enrollment.objects.get(student=self.student, course=self.course)
        self.assertTrue(enrollment.is_paid)

        response = self.client.post(reverse('courses:mark_complete', args=[self.course.slug, self.lesson.id]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(LessonCompletion.objects.filter(student=self.student, lesson=self.lesson).exists())
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.progress_percent, 100)

        response = self.client.get(reverse('certificates:download', args=[self.course.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')

    def test_lesson_api_requires_paid_enrollment(self):
        self.client.login(username='learner', password='pass')
        url = reverse('api:course_lessons', args=[self.course.slug])
        self.assertEqual(self.client.get(url).status_code, 403)
        Enrollment.objects.create(student=self.student, course=self.course, is_paid=True)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]['lessons'][0]['title'], 'Welcome')
