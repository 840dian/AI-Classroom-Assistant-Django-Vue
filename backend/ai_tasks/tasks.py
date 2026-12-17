from celery import shared_task
from django.conf import settings
from django.core.cache import cache
import requests
from .models import SummaryTask


@shared_task(bind=True, max_retries=2)
def generate_summary(self, task_id: int):
    try:
        task = SummaryTask.objects.get(id=task_id)
        task.status = 'running'
        task.save(update_fields=['status'])

        cache_key = f"summary:task:{task_id}"
        cached = cache.get(cache_key)
        if cached:
            task.result = cached
            task.status = 'done'
            task.save()
            return cached

        url = f"{settings.DEEPSEEK_BASE_URL}/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": "你是一个学校教学助手，请用简洁中文总结以下内容，提炼重点。"},
                {"role": "user", "content": task.prompt},
            ],
        }

        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]

        task.result = content
        task.status = 'done'
        task.save()
        cache.set(cache_key, content, timeout=3600)
        return content

    except Exception as exc:
        try:
            task = SummaryTask.objects.get(id=task_id)
            task.status = 'failed'
            task.save(update_fields=['status'])
        except Exception:
            pass
        raise self.retry(exc=exc, countdown=5)