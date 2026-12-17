# @Time    : 2026/12/16 15:50
# @Author  : weiyucheng
# @File    : utils.py
def has_schedule_conflict(user, course):
    new_slots = list(course.schedules.all())
    if not new_slots:
        return False

    enrolled = user.enrolled_courses.all()
    for c in enrolled:
        for s in c.schedules.all():
            for ns in new_slots:
                if s.weekday == ns.weekday:
                    if not (s.end_period < ns.start_period or ns.end_period < s.start_period):
                        return True
    return False