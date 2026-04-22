from django.db import models
from django.utils import timezone


class Faculty(models.Model):
    """
    Represents a faculty member (teacher) in the training system.
    """
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('on_leave', 'On Leave'),
        ('retired', 'Retired'),
    ]
    
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    department = models.CharField(max_length=255, blank=True, null=True)
    join_date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Faculties'
    
    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"
    
    def get_skills_by_level(self, level):
        """
        Get all skills for this faculty at a specific level.
        level: 0 (Not Skilled), 1 (In-Upgrade), 2 (Skilled)
        """
        return self.skills.filter(skill_level=level)
    
    def can_teach_subject(self, subject):
        """
        Check if this faculty is skilled or in-upgrade for a subject.
        Returns True if skill_level is 1 (In-Upgrade) or 2 (Skilled).
        """
        try:
            skill = self.skills.get(subject=subject)
            return skill.skill_level >= 1  # 1 (In-Upgrade) or 2 (Skilled)
        except FacultySkill.DoesNotExist:
            return False
    
    def get_skill_summary(self):
        """
        Returns a dictionary with counts of skills at each level.
        """
        return {
            'skilled': self.get_skills_by_level(2).count(),
            'in_upgrade': self.get_skills_by_level(1).count(),
            'not_skilled': self.get_skills_by_level(0).count(),
        }


class Subject(models.Model):
    """
    Represents a subject/course that can be taught.
    """
    name = models.CharField(max_length=255, unique=True)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['code']
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class Semester(models.Model):
    """
    Represents a fixed academic semester (no year or date range needed).
    Admin can define custom semester names like "Spring", "Fall", etc.
    A semester contains multiple subjects.
    """
    name = models.CharField(max_length=255, unique=True)  # e.g., "Spring", "Fall", etc.
    order = models.PositiveIntegerField(default=0, help_text="Display order in matrix and admin")
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order', 'name']
    
    def __str__(self):
        return self.name


class SemesterSubject(models.Model):
    """
    Links subjects to semesters with an ordering field.
    A semester has multiple subjects, and the same subject can appear in multiple semesters.
    """
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name='subjects')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='semesters')
    order = models.PositiveIntegerField(default=0)  # For ordering subjects within a semester
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['semester', 'subject']
        ordering = ['semester', 'order', 'subject__code']
    
    def __str__(self):
        return f"{self.semester} - {self.subject.code}"


class FacultySkill(models.Model):
    """
    Tracks the expertise level of a faculty member for a specific subject.
    Skill levels: 0 (Not Skilled/Red), 1 (In-Upgrade/Yellow), 2 (Skilled/Green)
    """
    SKILL_LEVEL_CHOICES = [
        (0, '🔴 Not Skilled'),
        (1, '🟡 In-Upgrade'),
        (2, '🟢 Skilled'),
    ]
    
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, related_name='skills')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='faculty_skills')
    skill_level = models.IntegerField(choices=SKILL_LEVEL_CHOICES, default=0)
    notes = models.TextField(blank=True, null=True, help_text="Track upgrade progress or special notes")
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['faculty', 'subject']
        ordering = ['faculty__name', 'subject__code']
    
    def __str__(self):
        return f"{self.faculty.name} - {self.subject.code} ({self.get_skill_level_display()})"
    
    def get_skill_level_color(self):
        """Returns emoji and label for the skill level."""
        colors = {0: ('🔴', 'Not Skilled'), 1: ('🟡', 'In-Upgrade'), 2: ('🟢', 'Skilled')}
        emoji, label = colors.get(self.skill_level, ('❓', 'Unknown'))
        return emoji, label


class FacultyAssignmentManager(models.Manager):
    """Custom manager for FacultyAssignment with helper methods."""
    
    def get_subjects_for_faculty_in_semester(self, faculty, semester):
        """
        Get all subjects that a faculty teaches in a specific semester.
        If faculty teaches full semester, returns all subjects in that semester.
        If faculty teaches specific subjects, returns only those subjects.
        """
        try:
            assignment = self.get(faculty=faculty, semester=semester)
            if assignment.teaches_full_semester:
                # Return all subjects in the semester
                return Subject.objects.filter(
                    semesters__semester=semester
                ).distinct()
            else:
                # Return only explicitly assigned subjects
                return assignment.subjects.all()
        except FacultyAssignment.DoesNotExist:
            return Subject.objects.none()


class FacultyAssignment(models.Model):
    """
    Represents a teaching assignment for a faculty member in a semester.
    Can either be full-semester (teaches all subjects) or partial (teaches specific subjects).
    """
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, related_name='assignments')
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name='assignments')
    teaches_full_semester = models.BooleanField(
        default=False,
        help_text="If True, faculty teaches all subjects in semester. If False, select specific subjects below."
    )
    subjects = models.ManyToManyField(
        Subject,
        blank=True,
        help_text="Only used if teaches_full_semester is False. Select specific subjects to assign."
    )
    assigned_date = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    objects = FacultyAssignmentManager()
    
    class Meta:
        unique_together = ['faculty', 'semester']
        ordering = ['semester', 'faculty__name']
    
    def __str__(self):
        if self.teaches_full_semester:
            return f"{self.faculty.name} - {self.semester} (Full Semester)"
        else:
            subject_count = self.subjects.count()
            return f"{self.faculty.name} - {self.semester} ({subject_count} subjects)"


class SkillUpgradeLog(models.Model):
    """
    Logs the history of skill level changes for audit trail and tracking.
    Auto-created when FacultySkill.skill_level is updated.
    """
    SKILL_LEVEL_CHOICES = [
        (0, '🔴 Not Skilled'),
        (1, '🟡 In-Upgrade'),
        (2, '🟢 Skilled'),
    ]
    
    faculty_skill = models.ForeignKey(FacultySkill, on_delete=models.CASCADE, related_name='upgrade_logs')
    previous_level = models.IntegerField(choices=SKILL_LEVEL_CHOICES, null=True, blank=True)
    new_level = models.IntegerField(choices=SKILL_LEVEL_CHOICES)
    notes = models.TextField(blank=True, null=True, help_text="Reason or details for the upgrade/downgrade")
    upgrade_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-upgrade_date']
        verbose_name_plural = 'Skill Upgrade Logs'
    
    def __str__(self):
        prev_label = dict(self.SKILL_LEVEL_CHOICES).get(self.previous_level, 'Unknown')
        new_label = dict(self.SKILL_LEVEL_CHOICES).get(self.new_level, 'Unknown')
        return (f"{self.faculty_skill.faculty.name} - {self.faculty_skill.subject.code}: "
                f"{prev_label} → {new_label} ({self.upgrade_date.strftime('%Y-%m-%d')})")


# ============ BATCH SCHEDULING MODULE ============

class Lab(models.Model):
    """
    Represents a physical lab/classroom where batches meet.
    """
    name = models.CharField(max_length=100, unique=True)  # e.g., "Lab213", "Lab215"
    capacity = models.PositiveIntegerField(default=30, help_text="Maximum number of students")
    location = models.CharField(max_length=255, blank=True, null=True)  # e.g., "Building A, Floor 2"
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} (Cap: {self.capacity})"


class TimeSlot(models.Model):
    """
    Represents a fixed time slot for classes (e.g., 9:00 AM - 11:00 AM).
    """
    start_time = models.TimeField()  # e.g., 09:00
    end_time = models.TimeField()    # e.g., 11:00
    order = models.PositiveIntegerField(default=0, help_text="Display order in timetable")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['order', 'start_time']
        unique_together = ['start_time', 'end_time']
    
    def __str__(self):
        start = self.start_time.strftime('%I:%M %p')
        end = self.end_time.strftime('%I:%M %p')
        return f"{start} - {end}"
    
    @property
    def duration_hours(self):
        """Calculate duration in hours."""
        from datetime import datetime, timedelta
        start_dt = datetime.combine(datetime.today(), self.start_time)
        end_dt = datetime.combine(datetime.today(), self.end_time)
        if end_dt < start_dt:
            end_dt += timedelta(days=1)
        return (end_dt - start_dt).seconds / 3600


class Batch(models.Model):
    """
    Represents a batch of students taking a course.
    """
    code = models.CharField(max_length=100, unique=True)  # e.g., "pr2-202305b", "AI-202601G"
    name = models.CharField(max_length=255, blank=True)  # e.g., "Programming 2 - Batch B"
    student_count = models.PositiveIntegerField()  # e.g., 20, 12
    start_date = models.DateField()  # When the batch starts
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, blank=True, related_name='batches')
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-start_date', 'code']
    
    def __str__(self):
        return f"{self.code} ({self.student_count} students)"


class DayOfWeek(models.Model):
    """
    Represents a day of the week with day group classification.
    """
    DAY_CHOICES = [
        (1, 'Monday'),
        (2, 'Tuesday'),
        (3, 'Wednesday'),
        (4, 'Thursday'),
        (5, 'Friday'),
        (6, 'Saturday'),
        (7, 'Sunday'),
    ]
    
    DAY_GROUP_CHOICES = [
        ('MWF', 'Monday, Wednesday, Friday'),
        ('TTS', 'Tuesday, Thursday, Saturday'),
        ('MTW', 'Monday, Tuesday, Wednesday'),
        ('TWTh', 'Tuesday, Wednesday, Thursday'),
        ('THF', 'Thursday, Friday'),
        ('MF', 'Monday, Friday'),
        ('ALL', 'All Days (Regular)'),
    ]
    
    day = models.IntegerField(choices=DAY_CHOICES, unique=True)  # 1=Monday, 2=Tuesday, etc.
    day_group = models.CharField(max_length=10, choices=DAY_GROUP_CHOICES, help_text="Which schedule group does this day belong to?")
    order = models.PositiveIntegerField(default=0)  # For ordering in displays
    
    class Meta:
        ordering = ['order', 'day']
    
    def __str__(self):
        return self.get_day_display()
    
    def get_short_name(self):
        """Return short day name (M, T, W, Th, F, S, Su)."""
        shorts = {1: 'M', 2: 'T', 3: 'W', 4: 'Th', 5: 'F', 6: 'S', 7: 'Su'}
        return shorts.get(self.day, '')


class BatchSchedule(models.Model):
    """
    Represents the schedule for a batch (which lab, time slot, faculty, and days).
    """
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name='schedules')
    lab = models.ForeignKey(Lab, on_delete=models.SET_NULL, null=True, related_name='schedules')
    time_slot = models.ForeignKey(TimeSlot, on_delete=models.SET_NULL, null=True, related_name='schedules')
    faculty = models.ForeignKey(Faculty, on_delete=models.SET_NULL, null=True, related_name='batch_schedules')
    days = models.ManyToManyField(DayOfWeek, related_name='batch_schedules', help_text="Days on which this schedule repeats")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['lab__name', 'time_slot__order', 'batch__code']
    
    def __str__(self):
        days_str = ', '.join([d.get_short_name() for d in self.days.all().order_by('order')])
        return f"{self.batch.code} - {self.lab} @ {self.time_slot} ({days_str})"
    
    def get_day_group(self):
        """Determine the day group (MWF, TTS, Regular) for this schedule."""
        day_groups = set(self.days.values_list('day_group', flat=True))
        if len(day_groups) == 1:
            return list(day_groups)[0]
        return 'MIXED'  # If multiple groups, it's mixed
