from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
import json
from .models import Faculty, Semester, Subject, FacultySkill, SemesterSubject


@ensure_csrf_cookie
def faculty_skills_matrix(request):
    """
    Display a matrix view of all faculties and their skill levels organized by semester.
    Layout:
    - Rows: Faculty (one row per faculty, appears only once)
    - Columns: Semesters (horizontally), with subjects as sub-columns
    - Cells: Skill level (color-coded, clickable to toggle)
    """
    
    # Get all semesters ordered by custom order field
    semesters = list(Semester.objects.all().order_by('order', 'name'))
    
    # Get all faculties
    faculties = list(Faculty.objects.all().order_by('name'))
    
    # For each semester, get its subjects
    semester_subjects = {}
    for semester in semesters:
        semester_subjects[semester.id] = list(
            SemesterSubject.objects.filter(semester=semester).select_related('subject').order_by('order')
        )
    
    # Build the matrix data
    matrix_data = []
    for faculty in faculties:
        faculty_row = {
            'faculty': faculty,
            'skills_by_semester': {}
        }
        
        # For each semester, get faculty's skills for that semester's subjects
        for semester in semesters:
            semester_subjects_list = semester_subjects[semester.id]
            skills = []
            
            for sem_subject in semester_subjects_list:
                subject = sem_subject.subject
                try:
                    skill = FacultySkill.objects.get(faculty=faculty, subject=subject)
                    skill_data = {
                        'id': skill.id,
                        'subject': subject,
                        'level': skill.skill_level,
                        'emoji': ['🔴', '🟡', '🟢'][skill.skill_level],
                        'label': ['Not Skilled', 'In-Upgrade', 'Skilled'][skill.skill_level]
                    }
                except FacultySkill.DoesNotExist:
                    skill_data = {
                        'id': None,
                        'subject': subject,
                        'level': None,
                        'emoji': '-',
                        'label': 'No Record'
                    }
                skills.append(skill_data)
            
            faculty_row['skills_by_semester'][semester.id] = skills
        
        matrix_data.append(faculty_row)
    
    context = {
        'matrix_data': matrix_data,
        'semesters': semesters,
        'semester_subjects': semester_subjects,
    }
    
    return render(request, 'main_app/faculty_skills_matrix.html', context)


@csrf_protect
@require_http_methods(["POST"])
def toggle_skill_level(request):
    """
    AJAX endpoint to toggle skill level: 0 → 1 → 2 → 0
    """
    try:
        data = json.loads(request.body)
        faculty_id = data.get('faculty_id')
        subject_id = data.get('subject_id')
        
        faculty = Faculty.objects.get(id=faculty_id)
        subject = Subject.objects.get(id=subject_id)
        
        skill, created = FacultySkill.objects.get_or_create(
            faculty=faculty,
            subject=subject,
            defaults={'skill_level': 0}
        )
        
        skill.skill_level = (skill.skill_level + 1) % 3
        skill.save()
        
        emoji_map = ['🔴', '🟡', '🟢']
        label_map = ['Not Skilled', 'In-Upgrade', 'Skilled']
        
        return JsonResponse({
            'success': True,
            'new_level': skill.skill_level,
            'emoji': emoji_map[skill.skill_level],
            'label': label_map[skill.skill_level]
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


# ============ BATCH SCHEDULING VIEWS ============

@ensure_csrf_cookie
def batch_timetable(request):
    """
    Display a matrix view of all batches organized by lab and time slot.
    Layout:
    - Rows: Labs
    - Columns: Time slots with 2 day group sub-columns (MWF, TTS)
    - Cells: Batch schedule with faculty, student count
    """
    from .models import Lab, TimeSlot, BatchSchedule, DayOfWeek
    from django.db.models import Q, Prefetch
    
    # Get filter parameters from request
    lab_id = request.GET.get('lab')
    faculty_id = request.GET.get('faculty')
    
    # Get all labs and time slots
    labs = Lab.objects.filter(is_active=True).order_by('name')
    time_slots = TimeSlot.objects.filter(is_active=True).order_by('order', 'start_time')
    
    # Get batch schedules with filters
    schedules_qs = BatchSchedule.objects.filter(is_active=True).select_related(
        'batch', 'lab', 'time_slot', 'faculty'
    ).prefetch_related('days')
    
    if lab_id:
        schedules_qs = schedules_qs.filter(lab_id=lab_id)
    if faculty_id:
        schedules_qs = schedules_qs.filter(faculty_id=faculty_id)
    
    # Build timetable matrix data grouped by day_group
    # Key format: "{lab_id}-{time_slot_id}-{day_group}" -> schedule
    timetable = {}
    for schedule in schedules_qs:
        day_group = schedule.get_day_group()
        key = f"{schedule.lab_id}-{schedule.time_slot_id}-{day_group}"
        timetable[key] = schedule
    
    # Get unique faculties for filter
    faculties = Faculty.objects.filter(batch_schedules__is_active=True).distinct().order_by('name')
    
    # Calculate faculty workload
    faculty_workload = {}
    for faculty in faculties:
        schedules = BatchSchedule.objects.filter(faculty=faculty, is_active=True).prefetch_related('days')
        total_hours = 0
        total_classes = 0
        for schedule in schedules:
            if schedule.time_slot:
                total_hours += schedule.time_slot.duration_hours * schedule.days.count()
                total_classes += schedule.days.count()
        faculty_workload[faculty.id] = {
            'hours': total_hours,
            'classes': total_classes
        }
    
    context = {
        'labs': labs,
        'time_slots': time_slots,
        'timetable': timetable,
        'faculties': faculties,
        'faculty_workload': faculty_workload,
        'selected_lab': lab_id,
        'selected_faculty': faculty_id,
        'day_groups': ['MWF', 'TTS'],  # Only 2 groups for display
    }
    
    return render(request, 'main_app/batch_timetable.html', context)
