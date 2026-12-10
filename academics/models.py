from django.db import models


class Department(models.Model):
    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=150)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.code} - {self.name}"


class AcademicYear(models.Model):
    name = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.name


class Section(models.Model):
    name = models.CharField(max_length=10, unique=True)

    def __str__(self):
        return self.name


class ClassGroup(models.Model):
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name='class_groups')
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT)
    section = models.ForeignKey(Section, on_delete=models.PROTECT)

    class Meta:
        unique_together = ('department', 'academic_year', 'section')

    def __str__(self):
        return f"{self.department.code} {self.academic_year.name} {self.section.name}"


class Subject(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name='subjects')
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name
