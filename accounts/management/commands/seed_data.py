from datetime import date, timedelta
import random

from django.core.management.base import BaseCommand

from academics.models import AcademicYear, ClassGroup, Department, Section, Subject
from accounts.models import User
from attendance.models import AttendanceRecord, AttendanceSession
from marks.models import InternalMarkRule, InternalMarkSlab
from people.models import (
    ClassTeacherAssignment,
    StaffProfile,
    StaffSubjectAssignment,
    StudentProfile,
)


class Command(BaseCommand):
    help = 'Creates demo college, staff, student, subject, mark and attendance data'

    def handle(self, *args, **options):
        self.stdout.write('Seeding database...')

        management, _ = User.objects.update_or_create(
            email='admin@college.edu',
            defaults={
                'username': 'admin',
                'role': User.Role.MANAGEMENT,
                'is_staff': True,
                'is_superuser': True,
                'must_change_password': False,
            },
        )
        management.set_password('Admin@123')
        management.save()

        second_year, _ = AcademicYear.objects.get_or_create(name='II')
        section_a, _ = Section.objects.get_or_create(name='A')

        departments = [
            ('CSE', 'Computer Science and Engineering'),
            ('AIML', 'Artificial Intelligence and Machine Learning'),
            ('ECE', 'Electronics and Communication Engineering'),
            ('AIDS', 'Artificial Intelligence and Data Science'),
        ]
        department_objects = {}
        for code, name in departments:
            department_objects[code], _ = Department.objects.get_or_create(code=code, defaults={'name': name})

        subject_names = [
            ('English', 'ENG'),
            ('Tamil', 'TAM'),
            ('Mathematics', 'MAT'),
            ('Programming', 'PROG'),
            ('Database Management', 'DBMS'),
            ('Data Structures', 'DS'),
        ]
        subject_objects = {}
        for code, name in departments:
            subject_objects[code] = {}
            for subject_name, subject_code in subject_names:
                subject_objects[code][subject_name], _ = Subject.objects.get_or_create(
                    code=f'{code}-{subject_code}',
                    defaults={
                        'name': subject_name,
                        'department': department_objects[code],
                    },
                )

        class_groups = {}
        for code in department_objects:
            class_groups[code], _ = ClassGroup.objects.get_or_create(
                department=department_objects[code],
                academic_year=second_year,
                section=section_a,
            )

        staff_data = [
            ('STF101', 'Dr. Aravind Kumar', 'aravind.cse@college.edu', 'CSE', 'Associate Professor'),
            ('STF102', 'Prof. Meena Sundaram', 'meena.aiml@college.edu', 'AIML', 'Assistant Professor'),
            ('STF103', 'Dr. Karthik Raja', 'karthik.ece@college.edu', 'ECE', 'Professor'),
            ('STF104', 'Prof. Priya Dharshini', 'priya.aids@college.edu', 'AIDS', 'Assistant Professor'),
            ('STF105', 'Prof. Senthil Nathan', 'senthil.common@college.edu', 'CSE', 'Assistant Professor'),
        ]
        staff_profiles = {}
        for staff_id, name, email, department_code, designation in staff_data:
            user, _ = User.objects.update_or_create(
                email=email,
                defaults={'username': staff_id, 'role': User.Role.STAFF, 'must_change_password': False},
            )
            user.set_password('Staff@123')
            user.save()
            profile, _ = StaffProfile.objects.update_or_create(
                staff_id=staff_id,
                defaults={
                    'user': user,
                    'department': department_objects[department_code],
                    'designation': designation,
                    'status': StaffProfile.Status.ACTIVE,
                },
            )
            staff_profiles[staff_id] = profile

        for staff_id in ('STF101', 'STF102', 'STF103', 'STF104'):
            department_code = staff_profiles[staff_id].department.code
            ClassTeacherAssignment.objects.update_or_create(
                staff=staff_profiles[staff_id],
                class_group=class_groups[department_code],
                academic_session='2026-2027',
                defaults={'is_current': True},
            )

            for subject_name in ('English', 'Tamil', 'Mathematics', 'Programming', 'Database Management', 'Data Structures'):
                StaffSubjectAssignment.objects.update_or_create(
                    staff=staff_profiles[staff_id],
                    subject=subject_objects[department_code][subject_name],
                    class_group=class_groups[department_code],
                )

        for subject_name in ('Mathematics', 'Data Structures'):
            for code in department_objects:
                StaffSubjectAssignment.objects.update_or_create(
                    staff=staff_profiles['STF105'],
                    subject=subject_objects[code][subject_name],
                    class_group=class_groups[code],
                )

        students = [
            ('21CS001', 'Arjun Krishnan', '2005-04-12', 'CSE'),
            ('21CS002', 'Divya Bharathi', '2005-07-19', 'CSE'),
            ('21CS003', 'Harish Shankar', '2005-01-25', 'CSE'),
            ('21CS004', 'Keerthana Devi', '2005-11-03', 'CSE'),
            ('21CS005', 'Vigneshwaran M', '2005-09-14', 'CSE'),
            ('21AM001', 'Sneha Rajendran', '2005-03-08', 'AIML'),
            ('21AM002', 'Rohit Balaji', '2005-06-21', 'AIML'),
            ('21AM003', 'Ananya Venkat', '2005-12-15', 'AIML'),
            ('21AM004', 'Pranav Nair', '2005-02-27', 'AIML'),
            ('21AM005', 'Varshini S', '2005-08-30', 'AIML'),
            ('21EC001', 'Gowtham Prakash', '2005-05-10', 'ECE'),
            ('21EC002', 'Nithya Shree', '2005-10-18', 'ECE'),
            ('21EC003', 'Santhosh Kumar', '2005-01-09', 'ECE'),
            ('21EC004', 'Pavithra R', '2005-07-04', 'ECE'),
            ('21EC005', 'Deepak Narayanan', '2005-09-22', 'ECE'),
            ('21AD001', 'Kavya Menon', '2005-04-28', 'AIDS'),
            ('21AD002', 'Rahul Subramanian', '2005-11-11', 'AIDS'),
            ('21AD003', 'Swetha Mohan', '2005-06-02', 'AIDS'),
            ('21AD004', 'Abishek V', '2005-03-17', 'AIDS'),
            ('21AD005', 'Janani Lakshmi', '2005-08-05', 'AIDS'),
        ]
        student_profiles = {}
        for register_no, name, dob_text, code in students:
            user, _ = User.objects.update_or_create(
                email=f'{register_no.lower()}@student.college.edu',
                defaults={
                    'username': register_no,
                    'role': User.Role.STUDENT,
                    'must_change_password': True,
                },
            )
            user.set_password(dob_text)
            user.save()
            profile, _ = StudentProfile.objects.update_or_create(
                register_no=register_no,
                defaults={
                    'user': user,
                    'name': name,
                    'date_of_birth': date.fromisoformat(dob_text),
                    'class_group': class_groups[code],
                    'status': 'ACTIVE',
                    'must_change_password': True,
                },
            )
            student_profiles[register_no] = profile

        rule, _ = InternalMarkRule.objects.update_or_create(
            name='Dummy Attendance Internal Marks',
            defaults={'maximum_marks': 5, 'is_active': True},
        )
        slab_data = [
            (95, 100, 5, 'Excellent attendance'),
            (90, 94.99, 4, 'Very good attendance'),
            (85, 89.99, 3, 'Good attendance'),
            (80, 84.99, 2, 'Satisfactory attendance'),
            (75, 79.99, 1, 'Minimum required attendance'),
            (0, 74.99, 0, 'Below minimum attendance'),
        ]
        InternalMarkSlab.objects.filter(rule=rule).delete()
        for minimum, maximum, marks, label in slab_data:
            InternalMarkSlab.objects.create(
                rule=rule,
                minimum_percentage=minimum,
                maximum_percentage=maximum,
                marks=marks,
                label=label,
            )

        today = date.today()
        random.seed(2007)
        staff_by_department = {
            'CSE': 'STF101',
            'AIML': 'STF102',
            'ECE': 'STF103',
            'AIDS': 'STF104',
        }
        for code, class_group in class_groups.items():
            profiles = [
                profile for profile in student_profiles.values()
                if profile.class_group_id == class_group.id
            ]
            staff = staff_profiles[staff_by_department[code]]
            for subject_name in ('English', 'Tamil', 'Mathematics', 'Programming', 'Database Management'):
                subject = subject_objects[code][subject_name]
                for day_index in range(12):
                    session_date = today - timedelta(days=day_index)
                    session, _ = AttendanceSession.objects.get_or_create(
                        class_group=class_group,
                        date=session_date,
                        period=((day_index % 6) + 1),
                        subject=subject,
                        defaults={'staff': staff},
                    )
                    for student_index, profile in enumerate(profiles):
                        status = 'PRESENT' if random.random() > (0.18 + student_index * 0.025) else 'ABSENT'
                        AttendanceRecord.objects.update_or_create(
                            session=session,
                            student=profile,
                            defaults={'status': status},
                        )

        self.stdout.write(self.style.SUCCESS('Dummy data created successfully'))
        self.stdout.write('')
        self.stdout.write('Management: admin@college.edu / Admin@123')
        self.stdout.write('Staff: staff email / Staff@123')
        self.stdout.write('Student: Register Number / DOB (YYYY-MM-DD), must change password')
