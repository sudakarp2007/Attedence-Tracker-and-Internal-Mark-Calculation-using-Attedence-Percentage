from django.db import models


class InternalMarkRule(models.Model):
    name = models.CharField(max_length=100)
    maximum_marks = models.DecimalField(max_digits=5, decimal_places=2, default=5)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class InternalMarkSlab(models.Model):
    rule = models.ForeignKey(InternalMarkRule, on_delete=models.CASCADE, related_name='slabs')
    minimum_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    maximum_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    marks = models.DecimalField(max_digits=5, decimal_places=2)
    label = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ('-minimum_percentage',)
