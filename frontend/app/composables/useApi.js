export function useApi() {
  const config = useRuntimeConfig()
  const apiBase = String(config.public.apiBase || 'http://localhost:8000').replace(/\/+$/, '')

  function resolveUrl(path) {
    if (!path) return ''
    if (/^https?:\/\//i.test(path)) return path
    return `${apiBase}${path.startsWith('/') ? '' : '/'}${path}`
  }

  function formatApiError(err, fallback = 'Произошла ошибка при обращении к серверу.') {
    const status = err?.status || err?.statusCode || err?.response?.status
    const data = err?.data || err?.response?._data

    if (!status) {
      return `Сервер анализа недоступен (${apiBase}). Проверьте, что backend запущен.`
    }

    if (data) {
      if (typeof data.detail === 'string' && data.detail.trim()) {
        return data.detail
      }
      if (Array.isArray(data.detail) && data.detail.length > 0) {
        const messages = data.detail
          .map((item) => item?.msg || (typeof item === 'string' ? item : ''))
          .filter(Boolean)
        if (messages.length > 0) {
          return `Ошибка параметров: ${messages.join('; ')}`
        }
      }
      if (typeof data.message === 'string' && data.message.trim()) {
        return data.message
      }
    }

    if (status === 413) {
      return 'Файл слишком большой. Максимально допустимый размер — 200 МБ.'
    }
    if (status === 415) {
      return 'Неподдерживаемый формат видео. Используйте .mp4, .avi, .mov, .mkv или .webm.'
    }
    if (status === 404) {
      return 'Запрошенные данные не найдены на сервере.'
    }
    if (status >= 500) {
      return 'Внутренняя ошибка сервера анализа. Попробуйте повторить запрос.'
    }

    return fallback
  }

  async function request(path, options = {}) {
    return await $fetch(resolveUrl(path), options)
  }

  async function getHealth() {
    return await request('/api/health', { method: 'GET' })
  }

  async function getClassesConfig() {
    return await request('/api/config/classes', { method: 'GET' })
  }

  async function uploadVideo(file) {
    const formData = new FormData()
    formData.append('file', file)
    return await request('/api/videos/upload', {
      method: 'POST',
      body: formData,
    })
  }

  async function loadDemoVideo() {
    return await request('/api/videos/demo', { method: 'POST' })
  }

  function getPreviewUrl(video) {
    if (!video) return ''
    if (video.preview_url) return resolveUrl(video.preview_url)
    if (video.id) return resolveUrl(`/api/videos/${video.id}/preview`)
    return ''
  }

  async function createJob(payload) {
    return await request('/api/jobs', {
      method: 'POST',
      body: payload,
    })
  }

  async function getJobs() {
    return await request('/api/jobs', { method: 'GET' })
  }

  async function getJob(jobId) {
    return await request(`/api/jobs/${encodeURIComponent(jobId)}`, { method: 'GET' })
  }

  async function deleteJob(jobId) {
    await request(`/api/jobs/${encodeURIComponent(jobId)}`, { method: 'DELETE' })
  }

  function getJobVideoUrl(job) {
    if (!job) return ''
    if (job.video_meta?.output_video_url) {
      return resolveUrl(job.video_meta.output_video_url)
    }
    if (job.id) {
      return resolveUrl(`/api/jobs/${encodeURIComponent(job.id)}/video`)
    }
    return ''
  }

  function getJobExportUrl(jobId, format) {
    return resolveUrl(
      `/api/jobs/${encodeURIComponent(jobId)}/export?format=${encodeURIComponent(format)}`
    )
  }

  async function downloadJobExport(jobId, format) {
    const url = getJobExportUrl(jobId, format)
    const response = await fetch(url)
    if (!response.ok) {
      let detail = ''
      try {
        const json = await response.json()
        detail = json?.detail || ''
      } catch {
        // ignore parse failure
      }
      throw {
        status: response.status,
        data: detail ? { detail } : null,
      }
    }

    const blob = await response.blob()
    const disposition = response.headers.get('content-disposition') || ''
    const match = disposition.match(/filename\*?=(?:UTF-8''|")?([^";\n]+)/i)
    const filename = match
      ? decodeURIComponent(match[1].replace(/"/g, ''))
      : `video-analytics-${String(jobId).slice(0, 8)}.${format}`

    const blobUrl = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = blobUrl
    link.download = filename
    document.body.appendChild(link)
    link.click()
    link.remove()
    setTimeout(() => URL.revokeObjectURL(blobUrl), 1000)
  }

  return {
    apiBase,
    resolveUrl,
    formatApiError,
    getHealth,
    getClassesConfig,
    uploadVideo,
    loadDemoVideo,
    getPreviewUrl,
    createJob,
    getJobs,
    getJob,
    deleteJob,
    getJobVideoUrl,
    getJobExportUrl,
    downloadJobExport,
  }
}
