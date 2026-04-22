from django.db.models.signals import post_save, m2m_changed, pre_save
from django.dispatch import receiver
from .models import FacultyAssignment, FacultySkill, SemesterSubject, SkillUpgradeLog


# Store the previous skill level before save (for upgrade logging)
_faculty_skill_previous_levels = {}


@receiver(pre_save, sender=FacultySkill)
def store_previous_skill_level(sender, instance, **kwargs):
    """
    Store the previous skill level before the model is saved.
    This helps us detect when skill_level changes so we can log it.
    """
    if instance.pk:
        try:
            old_instance = FacultySkill.objects.get(pk=instance.pk)
            _faculty_skill_previous_levels[instance.pk] = old_instance.skill_level
        except FacultySkill.DoesNotExist:
            pass


@receiver(post_save, sender=FacultySkill)
def log_skill_upgrade(sender, instance, created, **kwargs):
    """
    Log skill level changes to SkillUpgradeLog.
    If skill is newly created, use None as previous level.
    If skill is updated, compare with previous level stored in pre_save.
    """
    if created:
        # New skill created - log as upgrade from None/0 to new level
        SkillUpgradeLog.objects.create(
            faculty_skill=instance,
            previous_level=None,
            new_level=instance.skill_level,
            notes="Initial skill assignment"
        )
    else:
        # Skill updated - check if level changed
        previous_level = _faculty_skill_previous_levels.get(instance.pk, None)
        if previous_level != instance.skill_level:
            # Skill level changed, create log entry
            SkillUpgradeLog.objects.create(
                faculty_skill=instance,
                previous_level=previous_level,
                new_level=instance.skill_level,
                notes=instance.notes if instance.notes else ""
            )
            # Clean up stored value
            if instance.pk in _faculty_skill_previous_levels:
                del _faculty_skill_previous_levels[instance.pk]


@receiver(post_save, sender=FacultyAssignment)
def create_faculty_skills_on_assignment(sender, instance, created, **kwargs):
    """
    Auto-create FacultySkill records when a FacultyAssignment is created.
    If teaches_full_semester is True, create skills for all subjects in that semester.
    This signal is also triggered when teaches_full_semester is changed.
    """
    if not created and not hasattr(instance, '_creating_skills'):
        # Check if teaches_full_semester was just changed
        if instance._state.adding:
            return
    
    # Get the subjects to create skills for
    if instance.teaches_full_semester:
        # Get all subjects in the semester
        subjects = [
            sem_subj.subject 
            for sem_subj in SemesterSubject.objects.filter(semester=instance.semester)
        ]
    else:
        # This will be handled by the m2m signal
        return
    
    # Create FacultySkill records for each subject (if not already exists)
    for subject in subjects:
        FacultySkill.objects.get_or_create(
            faculty=instance.faculty,
            subject=subject,
            defaults={'skill_level': 0}  # Default to Not Skilled (Red)
        )


@receiver(m2m_changed, sender=FacultyAssignment.subjects.through)
def create_faculty_skills_on_subject_assignment(sender, instance, action, pk_set, **kwargs):
    """
    Auto-create FacultySkill records when subjects are added to a partial assignment.
    """
    # Only process post_add actions (when subjects are added)
    if action == 'post_add' and not instance.teaches_full_semester:
        for subject_id in pk_set:
            FacultySkill.objects.get_or_create(
                faculty=instance.faculty,
                subject_id=subject_id,
                defaults={'skill_level': 0}  # Default to Not Skilled (Red)
            )

