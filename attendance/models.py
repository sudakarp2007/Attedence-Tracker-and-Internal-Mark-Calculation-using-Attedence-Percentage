from django.conf import settings
from django.db import models

from academics.models import ClassGroup, Subject
from people.models import StaffProfile, StudentProfile


class AttendanceSession(models.Model):
    class_group = models.ForeignKey(ClassGroup, on_delete=models.PROTECT)
    date = models.DateField()
    period = models.PositiveSmallIntegerField()
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT)
    staff = models.ForeignKey(StaffProfile, on_delete=models.PROTECT)

    class Meta:
        unique_together = ('class_group', 'date', 'period', 'subject')


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'

    session = models.ForeignKey(AttendanceSession, on_delete=models.CASCADE, related_name='records')
    student = models.ForeignKey(StudentProfile, on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=Status.choices)

    class Meta:
        unique_together = ('session', 'student')


class AttendanceChangeLog(models.Model):
    record = models.ForeignKey(AttendanceRecord, on_delete=models.PROTECT)
    old_status = models.CharField(max_length=10)
    new_status = models.CharField(max_length=10)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    changed_at = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=255)
