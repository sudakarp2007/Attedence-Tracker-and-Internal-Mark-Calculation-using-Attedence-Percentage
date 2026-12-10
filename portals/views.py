from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.db.models import Count, Q
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from academics.models import Department
from accounts.models import User
from attendance.models import AttendanceRecord
from marks.models import InternalMarkRule
from people.models import (
    ClassTeacherAssignment,
    StaffProfile,
    StaffSubjectAssignment,
    StudentProfile,
)


def login_view(request):
    if request.user.is_authenticated:
        if request.user.must_change_password:
            return redirect('password_change')
        return redirect('dashboard')

    if request.method == 'POST':
        portal = request.POST.get('portal', '')
        password = request.POST.get('password', '')
        user = None

        if portal in (User.Role.MANAGEMENT, User.Role.STAFF):
            email = request.POST.get('email', '').strip().lower()
            candidate = User.objects.filter(email__iexact=email, role=portal).first()
            if candidate:
                user = authenticate(request, email=candidate.email, password=password)
        elif portal == User.Role.STUDENT:
            register_no = request.POST.get('register_no', '').strip()
            student = StudentProfile.objects.select_related('user').filter(
                register_no__iexact=register_no,
                status='ACTIVE',
                user__role=User.Role.STUDENT,
            ).first()
            if student:
                user = authenticate(request, email=student.user.email, password=password)

        if user and user.is_active_account:
            if user.role == User.Role.STAFF:
                profile = StaffProfile.objects.filter(user=user, status=StaffProfile.Status.ACTIVE).first()
                if profile is None:
                    user = None
            elif user.role == User.Role.STUDENT:
                profile = StudentProfile.objects.filter(user=user, status='ACTIVE').first()
                if profile is None:
                    user = None
                elif profile.must_change_password and not user.must_change_password:
                    user.must_change_password = True
                    user.save(update_fields=['must_change_password'])

        if user and user.is_active_account:
            login(request, user)
            if user.must_change_password:
                return redirect('password_change')
            return redirect('dashboard')

        messages.error(request, 'Login details are incorrect or this account cannot use that portal.')

    return render(request, 'portals/login.html')


@login_required
def password_change_view(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            user.must_change_password = False
            user.save(update_fields=['password', 'must_change_password'])
            StudentProfile.objects.filter(user=user).update(must_change_password=False)
            update_session_auth_hash(request, user)
            messages.success(request, 'Password updated successfully.')
            return redirect('dashboard')
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'portals/password_change.html', {'form': form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard_view(request):
    user = request.user
    if user.must_change_password:
        return redirect('password_change')
    if not user.is_active_account:
        logout(request)
        return redirect('login')

    context = {
        'display_name': user.get_full_name() or user.username or user.email,
        'today': timezone.localdate(),
        'is_development_data': settings.DEBUG,
    }

    if user.role == User.Role.MANAGEMENT:
        departments = Department.objects.filter(is_active=True).annotate(
            student_count=Count('class_groups__students', filter=Q(class_groups__students__status='ACTIVE'), distinct=True),
            class_count=Count('class_groups', distinct=True),
        ).order_by('code')
        staff = StaffProfile.objects.select_related('user', 'department').order_by('staff_id')
        students = StudentProfile.objects.select_related(
            'class_group__department',
            'class_group__academic_year',
            'class_group__section',
        ).order_by('register_no')
        records = AttendanceRecord.objects.all()
        present_count = records.filter(status=AttendanceRecord.Status.PRESENT).count()
        absent_count = records.filter(status=AttendanceRecord.Status.ABSENT).count()
        total_records = present_count + absent_count
        context.update({
            'departments': departments,
            'staff_list': staff,
            'students': students,
            'department_count': departments.count(),
            'staff_count': staff.filter(status=StaffProfile.Status.ACTIVE).count(),
            'student_count': students.filter(status='ACTIVE').count(),
            'present_count': present_count,
            'absent_count': absent_count,
            'attendance_percentage': round(present_count * 100 / total_records, 1) if total_records else 0,
        })
    elif user.role == User.Role.STAFF:
        profile = StaffProfile.objects.select_related('department', 'user').filter(
            user=user,
            status=StaffProfile.Status.ACTIVE,
        ).first()
        if profile is None:
            return HttpResponseForbidden('This staff account has no active staff profile.')
        teacher_assignments = ClassTeacherAssignment.objects.filter(
            staff=profile,
            is_current=True,
        ).select_related(
            'class_group__department',
            'class_group__academic_year',
            'class_group__section',
        )
        subject_assignments = StaffSubjectAssignment.objects.filter(
            staff=profile,
        ).select_related(
            'subject',
            'class_group__department',
            'class_group__academic_year',
            'class_group__section',
        ).order_by('class_group__department__code', 'subject__name')
        context.update({
            'staff_profile': profile,
            'teacher_assignments': teacher_assignments,
            'subject_assignments': subject_assignments,
            'class_teacher_count': teacher_assignments.count(),
            'subject_assignment_count': subject_assignments.count(),
        })
    elif user.role == User.Role.STUDENT:
        student = StudentProfile.objects.select_related(
            'class_group__department',
            'class_group__academic_year',
            'class_group__section',
        ).filter(user=user, status='ACTIVE').first()
        if student is None:
            return HttpResponseForbidden('This student account has no active student profile.')

        records = AttendanceRecord.objects.filter(student=student).select_related('session__subject')
        subject_records = records.values(
            'session__subject__name',
            'session__subject__code',
        ).annotate(
            conducted=Count('id'),
            attended=Count('id', filter=Q(status=AttendanceRecord.Status.PRESENT)),
        ).order_by('session__subject__name')
        total_classes = records.count()
        attended_classes = records.filter(status=AttendanceRecord.Status.PRESENT).count()
        attendance_percentage = round(attended_classes * 100 / total_classes, 1) if total_classes else 0
        rule = InternalMarkRule.objects.filter(is_active=True).order_by('-id').first()

        subject_summaries = []
        for item in subject_records:
            conducted = item['conducted']
            attended = item['attended']
            percentage = Decimal(attended * 100) / Decimal(conducted) if conducted else Decimal('0')
            slab = None
            if rule:
                slab = rule.slabs.filter(
                    minimum_percentage__lte=percentage,
                    maximum_percentage__gte=percentage,
                ).first()
            subject_summaries.append({
                'name': item['session__subject__name'],
                'code': item['session__subject__code'],
                'conducted': conducted,
                'attended': attended,
                'missed': conducted - attended,
                'percentage': percentage,
                'slab': slab,
            })

        context.update({
            'student': student,
            'subject_summaries': subject_summaries,
            'total_classes': total_classes,
            'attended_classes': attended_classes,
            'missed_classes': total_classes - attended_classes,
            'attendance_percentage': attendance_percentage,
            'mark_rule': rule,
            'is_demo_rule': bool(rule and rule.name.lower().startswith('dummy')),
        })
    else:
        return HttpResponseForbidden('This account does not have a supported portal role.')

    return render(request, 'portals/dashboard.html', context)
