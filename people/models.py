from django.conf import settings
from django.db import models

from academics.models import ClassGroup, Department, Subject


class StaffProfile(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        FORMER = 'FORMER', 'Former'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    staff_id = models.CharField(max_length=20, unique=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT)
    designation = models.CharField(max_length=100)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)

    def __str__(self):
        return f"{self.staff_id} - {self.user.get_full_name()}"


class StudentProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    register_no = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    date_of_birth = models.DateField()
    class_group = models.ForeignKey(ClassGroup, on_delete=models.PROTECT, related_name='students')
    status = models.CharField(max_length=10, choices=(('ACTIVE', 'Active'), ('INACTIVE', 'Inactive')), default='ACTIVE')
    must_change_password = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.register_no} - {self.name}"


class StaffSubjectAssignment(models.Model):
    staff = models.ForeignKey(StaffProfile, on_delete=models.PROTECT, related_name='subject_assignments')
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT)
    class_group = models.ForeignKey(ClassGroup, on_delete=models.PROTECT)

    class Meta:
        unique_together = ('staff', 'subject', 'class_group')


class ClassTeacherAssignment(models.Model):
    staff = models.ForeignKey(StaffProfile, on_delete=models.PROTECT, related_name='class_teacher_assignments')
    class_group = models.ForeignKey(ClassGroup, on_delete=models.PROTECT)
    academic_session = models.CharField(max_length=20)
    is_current = models.BooleanField(default=True)
