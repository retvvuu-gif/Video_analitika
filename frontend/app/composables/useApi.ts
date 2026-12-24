import type {
  ClassesConfig,
  CreateJobPayload,
  ExportFormat,
  HealthResponse,
  JobDetail,
  JobSummary,
  VideoInfo,
} from '~/types/analytics'

interface ApiErrorLike {
  status?: number
  statusCode?: number
  response?: {
    status?: number
    _data?: {
      detail?: string | Array<{ msg?: string } | string>
      message?: string
    }
  }
  data?: {
    detail?: string | Array<{ msg?: string } | string>
    message?: string
  } | null
}

export function useApi() {
  const config = useRuntimeConfig()
  const apiBase = String(config.public.apiBase || 'http://localhost:8000').replace(/\/+$/, '')

  function resolveUrl(path: string | null | undefined): string {
    if (!path) return ''
    if (/^https?:\/\//i.test(path)) return path
    return `${apiBase}${path.startsWith('/') ? '' : '/'}${path}`
  }

  function formatApiError(
    err: unknown,
    fallback = 'Произошла ошибка при обращении к серверу.'
  ): string {
    const errorObj = (err || {}) as ApiErrorLike
    const status = errorObj.status || errorObj.statusCode || errorObj.response?.status
    const data = errorObj.data || errorObj.response?._data

    if (!status) {
      return `Сервер анализа недоступен (${apiBase}). Проверьте, что backend запущен.`
    }

    if (data) {
      if (typeof data.detail === 'string' && data.detail.trim()) {
        return data.detail
      }
      if (Array.isArray(data.detail) && data.detail.length > 0) {
        const messages = data.detail
          .map((item) => (typeof item === 'string' ? item : item?.msg || ''))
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

  async function request<T>(path: string, options: Parameters<typeof $fetch>[1] = {}): Promise<T> {
    return (await $fetch(resolveUrl(path), options)) as T
  }

  async function getHealth(): Promise<HealthResponse> {
    return await request<HealthResponse>('/api/health', { method: 'GET' })
  }

  async function getClassesConfig(): Promise<ClassesConfig> {
    return await request<ClassesConfig>('/api/config/classes', { method: 'GET' })
  }

  async function uploadVideo(file: File): Promise<VideoInfo> {
    const formData = new FormData()
    formData.append('file', file)
    return await request<VideoInfo>('/api/videos/upload', {
      method: 'POST',
      body: formData,
    })
  }

  async function loadDemoVideo(): Promise<VideoInfo> {
    return await request<VideoInfo>('/api/videos/demo', { method: 'POST' })
  }

  function getPreviewUrl(video: VideoInfo | null | undefined): string {
    if (!video) return ''
    if (video.preview_url) return resolveUrl(video.preview_url)
    if (video.id) return resolveUrl(`/api/videos/${video.id}/preview`)
    return ''
  }

  async function createJob(payload: CreateJobPayload): Promise<JobDetail> {
    return await request<JobDetail>('/api/jobs', {
      method: 'POST',
      body: payload,
    })
  }

  async function getJobs(): Promise<JobSummary[]> {
    return await request<JobSummary[]>('/api/jobs', { method: 'GET' })
  }

  async function getJob(jobId: string): Promise<JobDetail> {
    return await request<JobDetail>(`/api/jobs/${encodeURIComponent(jobId)}`, { method: 'GET' })
  }

  async function deleteJob(jobId: string): Promise<void> {
    await request<void>(`/api/jobs/${encodeURIComponent(jobId)}`, { method: 'DELETE' })
  }

  function getJobVideoUrl(job: JobDetail | null | undefined): string {
    if (!job) return ''
    if (job.video_meta?.output_video_url) {
      return resolveUrl(job.video_meta.output_video_url)
    }
    if (job.id) {
      return resolveUrl(`/api/jobs/${encodeURIComponent(job.id)}/video`)
    }
    return ''
  }

  function getJobExportUrl(jobId: string, format: ExportFormat): string {
    return resolveUrl(
      `/api/jobs/${encodeURIComponent(jobId)}/export?format=${encodeURIComponent(format)}`
    )
  }

  async function downloadJobExport(jobId: string, format: ExportFormat): Promise<void> {
    const url = getJobExportUrl(jobId, format)
    const response = await fetch(url)
    if (!response.ok) {
      let detail = ''
      try {
        const json = (await response.json()) as { detail?: string }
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
    const filename = match?.[1]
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
