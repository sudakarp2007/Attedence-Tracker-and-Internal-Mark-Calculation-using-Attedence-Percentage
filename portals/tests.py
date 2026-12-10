from datetime import date

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from academics.models import AcademicYear, ClassGroup, Department, Section
from people.models import StaffProfile, StudentProfile


class PortalLoginTests(TestCase):
    def setUp(self):
        department = Department.objects.create(code='CSE', name='Computer Science')
        year = AcademicYear.objects.create(name='II')
        section = Section.objects.create(name='A')
        self.class_group = ClassGroup.objects.create(
            department=department,
            academic_year=year,
            section=section,
        )
        self.department = department

    def test_staff_login_requires_staff_portal_and_active_profile(self):
        user = User.objects.create_user(
            username='STF900',
            email='staff@example.edu',
            password='SafePassword123!',
            role=User.Role.STAFF,
        )
        StaffProfile.objects.create(
            user=user,
            staff_id='STF900',
            department=self.department,
            designation='Teacher',
        )

        response = self.client.post(reverse('login'), {
            'portal': User.Role.STAFF,
            'email': 'staff@example.edu',
            'password': 'SafePassword123!',
        })

        self.assertRedirects(response, reverse('dashboard'))
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_student_first_login_requires_password_change_from_profile_flag(self):
        user = User.objects.create_user(
            username='21CS900',
            email='21cs900@student.example.edu',
            password='2005-04-12',
            role=User.Role.STUDENT,
            must_change_password=False,
        )
        StudentProfile.objects.create(
            user=user,
            register_no='21CS900',
            name='Test Student',
            date_of_birth=date(2005, 4, 12),
            class_group=self.class_group,
            must_change_password=True,
        )

        response = self.client.post(reverse('login'), {
            'portal': User.Role.STUDENT,
            'register_no': '21CS900',
            'password': '2005-04-12',
        })

        self.assertRedirects(response, reverse('password_change'))
        self.assertTrue(User.objects.get(pk=user.pk).must_change_password)
        self.assertRedirects(self.client.get(reverse('dashboard')), reverse('password_change'))

    def test_student_can_change_temporary_password_and_continue(self):
        user = User.objects.create_user(
            username='21CS902',
            email='21cs902@student.example.edu',
            password='2005-04-12',
            role=User.Role.STUDENT,
            must_change_password=True,
        )
        StudentProfile.objects.create(
            user=user,
            register_no='21CS902',
            name='Test Student',
            date_of_birth=date(2005, 4, 12),
            class_group=self.class_group,
            must_change_password=True,
        )
        self.client.post(reverse('login'), {
            'portal': User.Role.STUDENT,
            'register_no': '21CS902',
            'password': '2005-04-12',
        })

        response = self.client.post(reverse('password_change'), {
            'old_password': '2005-04-12',
            'new_password1': 'CampusAccess902!',
            'new_password2': 'CampusAccess902!',
        })

        user.refresh_from_db()
        profile = StudentProfile.objects.get(user=user)
        self.assertRedirects(response, reverse('dashboard'))
        self.assertFalse(user.must_change_password)
        self.assertFalse(profile.must_change_password)
        self.assertTrue(user.check_password('CampusAccess902!'))

    def test_staff_credentials_cannot_sign_in_through_management_portal(self):
        user = User.objects.create_user(
            username='STF901',
            email='staff2@example.edu',
            password='SafePassword123!',
            role=User.Role.STAFF,
        )
        StaffProfile.objects.create(
            user=user,
            staff_id='STF901',
            department=self.department,
            designation='Teacher',
        )

        response = self.client.post(reverse('login'), {
            'portal': User.Role.MANAGEMENT,
            'email': 'staff2@example.edu',
            'password': 'SafePassword123!',
        })

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
