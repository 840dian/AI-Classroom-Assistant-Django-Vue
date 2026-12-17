# @Time    : 2026/12/16 15:50
# @Author  : weiyucheng
# @File    : utils.py
from datetime import datetime, timedelta

PERIOD_START = {
    1: (8, 0), 2: (8, 55), 3: (9, 50), 4: (10, 45), 5: (11, 40),
    6: (13, 30), 7: (14, 25), 8: (15, 20), 9: (16, 15), 10: (17, 10),
}

def get_user_schedule_context(user):
    """生成给 AI 用的个人课表上下文"""
    if user.role == 'teacher':
        courses = user.taught_courses.all()
    else:
        courses = user.enrolled_courses.all()

    lines = []
    for c in courses:
        for s in c.schedules.all():
            start_h, start_m = PERIOD_START[s.start_period]
            end_h, end_m = PERIOD_START[s.end_period]
            lines.append(
                f"课程：{c.name}（代码 {c.code}），星期{s.weekday}，"
                f"第{s.start_period}-{s.end_period}节（{start_h:02d}:{start_m:02d}-{end_h:02d}:{end_m:02d}）"
            )
    return '\n'.join(lines) or '暂无课程安排'