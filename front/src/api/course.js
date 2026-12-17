import request from './request'

export const getCourses = () => request.get('/courses/')
export const getAllCourses = () => request.get('/courses/all/')
export const createCourse = (data) => request.post('/courses/', data)
export const getCourseDetail = (id) => request.get(`/courses/${id}/`)
export const joinCourse = (data) => {
  if (typeof data === 'string') {
    return request.post('/courses/join/', { invite_code: data })
  }
  return request.post('/courses/join/', data)
}
export const askCourse = (data) => request.post('/courses/ask/', data)
// SSE 流式问答 —— fetch 直接拿 ReadableStream
export const askCourseStream = async function (data, onChunk, onDone, onError) {
  const token = localStorage.getItem('access_token') || ''
  const resp = await fetch(`${request.defaults.baseURL}/courses/ask/stream/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
    body: JSON.stringify(data),
  })
  if (!resp.ok) {
    throw new Error(`HTTP ${resp.status}`)
  }
  const reader = resp.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    // SSE 事件以 \n\n 分隔
    let idx
    while ((idx = buffer.indexOf('\n\n')) !== -1) {
      const raw = buffer.slice(0, idx)
      buffer = buffer.slice(idx + 2)
      // 只取 "data: " 行
      const line = raw.split('\n').find((l) => l.startsWith('data:'))
      if (!line) continue
      try {
        const payload = JSON.parse(line.slice(5).trim())
        if (payload.type === 'text') onChunk(payload.content)
        else if (payload.type === 'done') onDone(payload.from_cache)
        else if (payload.type === 'error') onError(payload.detail)
      } catch (e) {
        // 忽略解析错误
      }
    }
  }
}
export const toggleCourseOpen = (id, is_open) =>
  request.patch(`/courses/${id}/toggle-open/`, { is_open })
export const uploadMaterial = (courseId, formData) =>
  request.post(`/courses/${courseId}/materials/`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
export const deleteCourse = (id) =>
  request.delete(`/courses/${id}/delete/`)

export const leaveCourse = (id) =>
  request.delete(`/courses/${id}/leave/`)
export const getCourseStudents = (courseId) => request.get(`/courses/${courseId}/students/`)
export const removeCourseStudent = (courseId, userId) =>
  request.delete(`/courses/${courseId}/students/${userId}/remove/`)