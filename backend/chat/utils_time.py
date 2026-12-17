# @Time    : 2026/12/16 15:56
# @Author  : weiyucheng
# @File    : util_time.py
PERIOD_START = {
    1: (8, 0), 2: (8, 55), 3: (9, 50), 4: (10, 45), 5: (11, 40),
    6: (13, 30), 7: (14, 25), 8: (15, 20), 9: (16, 15), 10: (17, 10),
}


PERIOD_START = {
    1: (8, 0), 2: (8, 55), 3: (9, 50), 4: (10, 45), 5: (11, 40),
    6: (13, 30), 7: (14, 25), 8: (15, 20), 9: (16, 15), 10: (17, 10),
}


def get_user_schedule_context(user):
    if user.role == 'teacher':
        courses = user.taught_courses.all()
    else:
        courses = user.enrolled_courses.all()

    lines = []
    for c in courses:
        for s in c.schedules.all():
            start = PERIOD_START.get(s.start_period)
            end = PERIOD_START.get(s.end_period)
            if not start or not end:
                lines.append(
                    f"课程：{c.name}（代码 {getattr(c, 'code', '')}），星期{s.weekday}，"
                    f"第{s.start_period}-{s.end_period}节（时间段数据异常）"
                )
                continue
            start_h, start_m = start
            end_h, end_m = end
            lines.append(
                f"课程：{c.name}（代码 {getattr(c, 'code', '')}），星期{s.weekday}，"
                f"第{s.start_period}-{s.end_period}节（{start_h:02d}:{start_m:02d}-{end_h:02d}:{end_m:02d}）"
            )
    return '\n'.join(lines) or '暂无课程安排'