from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Faculty, Subject, Semester, SemesterSubject, FacultySkill, 
    FacultyAssignment, SkillUpgradeLog, Lab, TimeSlot, DayOfWeek, 
    Batch, BatchSchedule
)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    """Admin interface for Subject model."""
    list_display = ('code', 'name', 'semester_count')
    search_fields = ('code', 'name')
    readonly_fields = ('created_at', 'updated_at')
    
    def semester_count(self, obj):
        """Display count of semesters this subject is in."""
        return obj.semesters.count()
    semester_count.short_description = 'Semesters'


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    """Admin interface for Semester model."""
    list_display = ('name', 'order', 'is_active', 'subject_count')
    list_filter = ('is_active',)
    search_fields = ('name',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'order', 'is_active')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def subject_count(self, obj):
        """Display count of subjects in this semester."""
        return obj.subjects.count()
    subject_count.short_description = 'Subjects'


@admin.register(SemesterSubject)
class SemesterSubjectAdmin(admin.ModelAdmin):
    """Admin interface for SemesterSubject model (linking Semesters and Subjects)."""
    list_display = ('semester', 'subject', 'order')
    list_filter = ('semester', 'subject')
    search_fields = ('semester__name', 'subject__code', 'subject__name')
    ordering = ('semester', 'order')


class FacultySkillInline(admin.TabularInline):
    """Inline admin for FacultySkill allowing quick editing in Faculty view."""
    model = FacultySkill
    extra = 0
    fields = ('subject', 'skill_level_display', 'notes', 'updated_at')
    readonly_fields = ('skill_level_display', 'updated_at')
    
    def skill_level_display(self, obj):
        """Display skill level with emoji and color coding."""
        emoji, label = obj.get_skill_level_color()
        if obj.skill_level == 0:  # Not Skilled - Red
            color = '#ff4444'
        elif obj.skill_level == 1:  # In-Upgrade - Yellow
            color = '#ffbb33'
        else:  # Skilled - Green
            color = '#00c851'
        
        return format_html(
            '<span style="color: {}; font-weight: bold;">{} {}</span>',
            color,
            emoji,
            label
        )
    skill_level_display.short_description = 'Skill Level'


class FacultyAssignmentInline(admin.TabularInline):
    """Inline admin for FacultyAssignment allowing quick viewing in Faculty view."""
    model = FacultyAssignment
    extra = 0
    fields = ('semester', 'teaches_full_semester', 'subject_count', 'assigned_date')
    readonly_fields = ('subject_count', 'assigned_date')
    
    def subject_count(self, obj):
        """Display number of subjects assigned."""
        if obj.teaches_full_semester:
            return format_html(
                '<span style="color: green; font-weight: bold;">Full Semester '
                '({} subjects)</span>',
                obj.semester.subjects.count()
            )
        else:
            return format_html(
                '<span style="color: blue;">{} subject(s)</span>',
                obj.subjects.count()
            )
    subject_count.short_description = 'Assignment Type'


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    """Admin interface for Faculty model with inline skills and assignments."""
    list_display = ('name', 'email', 'status_badge', 'department', 'skill_summary', 'join_date')
    list_filter = ('status', 'department', 'created_at')
    search_fields = ('name', 'email', 'department')
    readonly_fields = ('created_at', 'updated_at', 'skill_overview')
    inlines = [FacultySkillInline, FacultyAssignmentInline]
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'email', 'status', 'department', 'join_date')
        }),
        ('Skill Overview', {
            'fields': ('skill_overview',),
            'description': 'Quick overview of faculty expertise'
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def status_badge(self, obj):
        """Display status with color coding."""
        colors = {
            'active': '#00c851',
            'inactive': '#ff4444',
            'on_leave': '#ffbb33',
            'retired': '#9933cc'
        }
        color = colors.get(obj.status, '#333333')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 10px; '
            'border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Status'
    
    def skill_summary(self, obj):
        """Display a summary of faculty skills in the list view."""
        summary = obj.get_skill_summary()
        return format_html(
            '<span style="color: green;">✓ {}</span> | '
            '<span style="color: orange;">◐ {}</span> | '
            '<span style="color: red;">✗ {}</span>',
            summary['skilled'],
            summary['in_upgrade'],
            summary['not_skilled']
        )
    skill_summary.short_description = 'Skills (Skilled | In-Upgrade | Not-Skilled)'
    
    def skill_overview(self, obj):
        """Display a detailed skill overview in the faculty detail page."""
        summary = obj.get_skill_summary()
        skilled = obj.get_skills_by_level(2)
        in_upgrade = obj.get_skills_by_level(1)
        not_skilled = obj.get_skills_by_level(0)
        
        html = '<div style="background-color: #f5f5f5; padding: 15px; border-radius: 5px;">'
        html += '<h3>Skill Summary</h3>'
        html += format_html(
            '<p><strong>🟢 Skilled ({}):</strong> {}</p>',
            summary['skilled'],
            ', '.join([str(s.subject.code) for s in skilled]) or 'None'
        )
        html += format_html(
            '<p><strong>🟡 In-Upgrade ({}):</strong> {}</p>',
            summary['in_upgrade'],
            ', '.join([str(s.subject.code) for s in in_upgrade]) or 'None'
        )
        html += format_html(
            '<p><strong>🔴 Not Skilled ({}):</strong> {}</p>',
            summary['not_skilled'],
            ', '.join([str(s.subject.code) for s in not_skilled]) or 'None'
        )
        html += '</div>'
        return format_html(html)
    skill_overview.short_description = ''


@admin.register(FacultySkill)
class FacultySkillAdmin(admin.ModelAdmin):
    """Admin interface for FacultySkill with color-coded display."""
    list_display = ('faculty', 'subject', 'skill_level_colorized', 'updated_at')
    list_filter = ('skill_level', 'faculty', 'subject')
    search_fields = ('faculty__name', 'subject__code', 'subject__name')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Assignment', {
            'fields': ('faculty', 'subject')
        }),
        ('Expertise', {
            'fields': ('skill_level', 'notes')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def skill_level_colorized(self, obj):
        """Display skill level with emoji and color coding."""
        colors = {0: '#ff4444', 1: '#ffbb33', 2: '#00c851'}
        emoji, label = obj.get_skill_level_color()
        color = colors.get(obj.skill_level, '#333333')
        
        return format_html(
            '<span style="background-color: {}; color: white; padding: 5px 10px; '
            'border-radius: 3px; font-weight: bold;">{} {}</span>',
            color,
            emoji,
            label
        )
    skill_level_colorized.short_description = 'Skill Level'


class FacultyAssignmentSubjectsInline(admin.TabularInline):
    """Inline for subjects in FacultyAssignment when teaches_full_semester is False."""
    model = FacultyAssignment.subjects.through
    extra = 0
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('subject')


@admin.register(FacultyAssignment)
class FacultyAssignmentAdmin(admin.ModelAdmin):
    """Admin interface for FacultyAssignment."""
    list_display = ('faculty', 'semester', 'assignment_type', 'subject_count', 'assigned_date')
    list_filter = ('teaches_full_semester', 'semester', 'assigned_date')
    search_fields = ('faculty__name', 'semester__name')
    fieldsets = (
        ('Assignment', {
            'fields': ('faculty', 'semester', 'teaches_full_semester')
        }),
        ('Subjects', {
            'fields': ('subjects',),
            'description': 'Only applies if teaches_full_semester is False'
        }),
        ('Metadata', {
            'fields': ('assigned_date', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    readonly_fields = ('assigned_date', 'updated_at')
    
    def assignment_type(self, obj):
        """Display assignment type with visual indicator."""
        if obj.teaches_full_semester:
            return format_html(
                '<span style="background-color: green; color: white; padding: 5px 10px; '
                'border-radius: 3px; font-weight: bold;">Full Semester</span>'
            )
        else:
            return format_html(
                '<span style="background-color: blue; color: white; padding: 5px 10px; '
                'border-radius: 3px; font-weight: bold;">Partial</span>'
            )
    assignment_type.short_description = 'Type'
    
    def subject_count(self, obj):
        """Display count of subjects assigned."""
        if obj.teaches_full_semester:
            count = obj.semester.subjects.count()
            return format_html(
                '<span style="color: green; font-weight: bold;">{} subjects '
                '(Full Semester)</span>',
                count
            )
        else:
            count = obj.subjects.count()
            return format_html(
                '<span style="color: blue; font-weight: bold;">{} subject(s)</span>',
                count
            )
    subject_count.short_description = 'Subjects Assigned'


class SkillUpgradeLogInline(admin.TabularInline):
    """Inline display of upgrade history in FacultySkill admin."""
    model = SkillUpgradeLog
    extra = 0
    fields = ('previous_level_display', 'new_level_display', 'notes', 'upgrade_date')
    readonly_fields = ('previous_level_display', 'new_level_display', 'upgrade_date')
    can_delete = False
    
    def previous_level_display(self, obj):
        """Display previous skill level."""
        if obj.previous_level is None:
            return format_html('<span style="color: gray;">-</span>')
        
        colors = {0: '#ff4444', 1: '#ffbb33', 2: '#00c851'}
        emoji_map = {0: '🔴', 1: '🟡', 2: '🟢'}
        label_map = {0: 'Not Skilled', 1: 'In-Upgrade', 2: 'Skilled'}
        
        color = colors.get(obj.previous_level, '#333333')
        emoji = emoji_map.get(obj.previous_level, '❓')
        label = label_map.get(obj.previous_level, 'Unknown')
        
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px;">{} {}</span>',
            color,
            emoji,
            label
        )
    previous_level_display.short_description = 'From'
    
    def new_level_display(self, obj):
        """Display new skill level with visual styling."""
        colors = {0: '#ff4444', 1: '#ffbb33', 2: '#00c851'}
        emoji_map = {0: '🔴', 1: '🟡', 2: '🟢'}
        label_map = {0: 'Not Skilled', 1: 'In-Upgrade', 2: 'Skilled'}
        
        color = colors.get(obj.new_level, '#333333')
        emoji = emoji_map.get(obj.new_level, '❓')
        label = label_map.get(obj.new_level, 'Unknown')
        
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-weight: bold;">{} {}</span>',
            color,
            emoji,
            label
        )
    new_level_display.short_description = 'To'


@admin.register(SkillUpgradeLog)
class SkillUpgradeLogAdmin(admin.ModelAdmin):
    """Admin interface for SkillUpgradeLog with timeline display."""
    list_display = ('faculty', 'subject', 'transition_display', 'notes_preview', 'upgrade_date')
    list_filter = ('upgrade_date', 'new_level', 'faculty_skill__faculty', 'faculty_skill__subject')
    search_fields = ('faculty_skill__faculty__name', 'faculty_skill__subject__code', 'notes')
    readonly_fields = ('faculty_skill', 'upgrade_date', 'timeline_display')
    date_hierarchy = 'upgrade_date'
    fieldsets = (
        ('Upgrade Details', {
            'fields': ('faculty_skill', 'previous_level', 'new_level', 'upgrade_date')
        }),
        ('Timeline', {
            'fields': ('timeline_display',)
        }),
        ('Notes', {
            'fields': ('notes',)
        })
    )
    
    def faculty(self, obj):
        """Display faculty name for easier filtering."""
        return obj.faculty_skill.faculty.name
    faculty.short_description = 'Faculty'
    
    def subject(self, obj):
        """Display subject code for easier filtering."""
        return obj.faculty_skill.subject.code
    subject.short_description = 'Subject'
    
    def transition_display(self, obj):
        """Display the transition with visual styling."""
        colors = {0: '#ff4444', 1: '#ffbb33', 2: '#00c851'}
        emoji_map = {0: '🔴', 1: '🟡', 2: '🟢'}
        label_map = {0: 'Not Skilled', 1: 'In-Upgrade', 2: 'Skilled'}
        
        # Previous level
        if obj.previous_level is None:
            prev_display = '-'
            prev_emoji = '❓'
        else:
            prev_color = colors.get(obj.previous_level, '#333333')
            prev_emoji = emoji_map.get(obj.previous_level, '❓')
            prev_label = label_map.get(obj.previous_level, 'Unknown')
            prev_display = format_html(
                '<span style="background-color: {}; color: white; padding: 2px 6px; '
                'border-radius: 2px;">{}</span>',
                prev_color,
                prev_emoji
            )
        
        # Arrow
        arrow = ' → '
        
        # New level
        new_color = colors.get(obj.new_level, '#333333')
        new_emoji = emoji_map.get(obj.new_level, '❓')
        new_label = label_map.get(obj.new_level, 'Unknown')
        new_display = format_html(
            '<span style="background-color: {}; color: white; padding: 2px 6px; '
            'border-radius: 2px; font-weight: bold;">{}</span>',
            new_color,
            new_emoji
        )
        
        return format_html('{} {} {}', prev_display, arrow, new_display)
    transition_display.short_description = 'Transition'
    
    def notes_preview(self, obj):
        """Display preview of notes (first 50 chars)."""
        if obj.notes:
            preview = obj.notes[:50]
            if len(obj.notes) > 50:
                preview += '...'
            return preview
        return '-'
    notes_preview.short_description = 'Notes'
    
    def timeline_display(self, obj):
        """Display a detailed timeline of all upgrades for this skill."""
        all_logs = obj.faculty_skill.upgrade_logs.all().order_by('upgrade_date')
        
        html = '<div style="background-color: #f9f9f9; padding: 15px; border-radius: 5px;">'
        html += '<h3>Skill Upgrade History for {} - {}</h3>'.format(
            obj.faculty_skill.faculty.name,
            obj.faculty_skill.subject.code
        )
        html += '<ol style="padding-left: 20px;">'
        
        colors = {0: '#ff4444', 1: '#ffbb33', 2: '#00c851'}
        emoji_map = {0: '🔴', 1: '🟡', 2: '🟢'}
        label_map = {0: 'Not Skilled', 1: 'In-Upgrade', 2: 'Skilled'}
        
        for log in all_logs:
            if log.previous_level is None:
                transition = 'Assigned → '
            else:
                prev_emoji = emoji_map.get(log.previous_level, '❓')
                transition = '{} → '.format(prev_emoji)
            
            new_emoji = emoji_map.get(log.new_level, '❓')
            new_label = label_map.get(log.new_level, 'Unknown')
            new_color = colors.get(log.new_level, '#333333')
            
            date_str = log.upgrade_date.strftime('%Y-%m-%d %H:%M')
            notes_str = ' ({})'.format(log.notes) if log.notes else ''
            
            line = '{} {} <span style="color: {}; font-weight: bold;"> {}{}{}</span>{}' .format(
                '', transition, new_color, new_emoji, new_label, date_str, notes_str
            )
            html += '<li>{}</li>'.format(line)
        
        html += '</ol></div>'
        return format_html(html)
    timeline_display.short_description = ''


# ============ BATCH SCHEDULING ADMIN ============

@admin.register(Lab)
class LabAdmin(admin.ModelAdmin):
    """Admin interface for Lab model."""
    list_display = ('name', 'capacity', 'location', 'is_active', 'batch_schedule_count')
    list_filter = ('is_active', 'capacity')
    search_fields = ('name', 'location')
    readonly_fields = ('created_at', 'updated_at')
    
    def batch_schedule_count(self, obj):
        """Display count of batch schedules in this lab."""
        return obj.schedules.count()
    batch_schedule_count.short_description = 'Active Schedules'


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    """Admin interface for TimeSlot model."""
    list_display = ('display_time', 'order', 'duration', 'is_active', 'batch_count')
    list_filter = ('is_active', 'order')
    list_editable = ('order',)
    ordering = ('order', 'start_time')
    
    def display_time(self, obj):
        """Display time slot in readable format."""
        return str(obj)
    display_time.short_description = 'Time Slot'
    
    def duration(self, obj):
        """Display duration in hours."""
        return f"{obj.duration_hours:.1f}h"
    duration.short_description = 'Duration'
    
    def batch_count(self, obj):
        """Display count of batches using this time slot."""
        return obj.schedules.count()
    batch_count.short_description = 'Batches'


@admin.register(DayOfWeek)
class DayOfWeekAdmin(admin.ModelAdmin):
    """Admin interface for DayOfWeek model."""
    list_display = ('get_day_display', 'day_group', 'order')
    list_filter = ('day_group',)
    list_editable = ('order',)
    ordering = ('order', 'day')


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    """Admin interface for Batch model."""
    list_display = ('code', 'student_count', 'subject', 'start_date', 'is_active', 'faculty_list')
    list_filter = ('is_active', 'subject', 'start_date')
    search_fields = ('code', 'name', 'subject__code')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('code', 'name', 'subject', 'student_count')
        }),
        ('Schedule', {
            'fields': ('start_date', 'is_active')
        }),
        ('Additional Info', {
            'fields': ('notes',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def faculty_list(self, obj):
        """Display list of faculty teaching this batch."""
        faculties = Faculty.objects.filter(batch_schedules__batch=obj).distinct()
        if faculties:
            return ', '.join([f.name for f in faculties])
        return '-'
    faculty_list.short_description = 'Faculty'


class BatchScheduleInline(admin.TabularInline):
    """Inline admin for BatchSchedule."""
    model = BatchSchedule
    extra = 1
    fields = ('batch', 'lab', 'time_slot', 'faculty', 'is_active')
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('batch', 'lab', 'time_slot', 'faculty')


@admin.register(BatchSchedule)
class BatchScheduleAdmin(admin.ModelAdmin):
    """Admin interface for BatchSchedule model."""
    list_display = ('batch', 'lab', 'time_slot', 'faculty', 'days_display', 'is_active')
    list_filter = (
        'is_active',
        ('lab', admin.RelatedOnlyFieldListFilter),
        ('faculty', admin.RelatedOnlyFieldListFilter),
        ('time_slot', admin.RelatedOnlyFieldListFilter),
        ('batch__subject', admin.RelatedOnlyFieldListFilter),
        ('batch__start_date', admin.DateFieldListFilter),
    )
    search_fields = ('batch__code', 'batch__name', 'faculty__name', 'lab__name')
    filter_horizontal = ('days',)
    readonly_fields = ('created_at', 'updated_at', 'day_group_display')
    fieldsets = (
        ('Schedule Assignment', {
            'fields': ('batch', 'lab', 'time_slot', 'faculty')
        }),
        ('Days', {
            'fields': ('days', 'day_group_display'),
            'description': 'Select the days this schedule repeats'
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def days_display(self, obj):
        """Display selected days in a compact format."""
        days = obj.days.all().order_by('order')
        if days:
            return ', '.join([d.get_short_name() for d in days])
        return '-'
    days_display.short_description = 'Days'
    
    def day_group_display(self, obj):
        """Display the day group classification."""
        return obj.get_day_group()
    day_group_display.short_description = 'Day Group'
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('batch', 'lab', 'time_slot', 'faculty')

