import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { FALLBACK_CLASSES_CONFIG, validateVideoFile } from '~/utils/formatters'

const POLL_INTERVAL_MS = 1500

export const useAnalyticsStore = defineStore('analytics', () => {
  const api = useApi()

  // Backend health
  const health = ref(null)
  const backendOnline = ref(false)
  const healthLoading = ref(false)
  const healthError = ref(null)

  // Classes config
  const classesConfig = ref({
    default_confidence: FALLBACK_CLASSES_CONFIG.default_confidence,
    default_classes: [...FALLBACK_CLASSES_CONFIG.default_classes],
    classes: FALLBACK_CLASSES_CONFIG.classes.map((item) => ({ ...item })),
  })
  const classesLoading = ref(false)

  // Current video & upload
  const currentVideo = ref(null)
  const uploadingVideo = ref(false)
  const loadingDemo = ref(false)
  const uploadError = ref(null)

  // Analysis parameters
  const selectedClasses = ref(FALLBACK_CLASSES_CONFIG.classes.map((item) => item.key))
  const confidence = ref(FALLBACK_CLASSES_CONFIG.default_confidence)
  const enableTracking = ref(true)
  const frameStride = ref(1)

  // ROI editor state
  const roiMode = ref('none') // 'none' | 'line' | 'zone'
  const roiName = ref('Контрольная линия')
  const roiPoints = ref([])
  const roiClosed = ref(false)

  // Jobs history & active job
  const jobs = ref([])
  const jobsLoading = ref(false)
  const jobsError = ref(null)

  const selectedJobId = ref(null)
  const currentJob = ref(null)
  const jobLoading = ref(false)
  const startingJob = ref(false)
  const jobError = ref(null)
  const exportError = ref(null)
  const exportingFormat = ref(null)
  const deletingJobId = ref(null)

  // UI navigation
  const activeTab = ref('setup') // 'setup' | 'results'

  // Polling internals
  const isPolling = ref(false)
  let pollTimer = null
  let pollJobId = null

  const classColorMap = computed(() => {
    const map = {}
    for (const cls of classesConfig.value.classes || []) {
      map[cls.key] = cls.color
    }
    return map
  })

  const classLabelMap = computed(() => {
    const map = {}
    for (const cls of classesConfig.value.classes || []) {
      map[cls.key] = cls.label
    }
    return map
  })

  const roiValidation = computed(() => {
    if (roiMode.value === 'none') {
      return { valid: true, message: null }
    }
    if (roiMode.value === 'line') {
      if (roiPoints.value.length !== 2) {
        return {
          valid: false,
          message: `Для линии подсчёта укажите ровно 2 точки на кадре (сейчас: ${roiPoints.value.length}).`,
        }
      }
      return { valid: true, message: null }
    }
    if (roiMode.value === 'zone') {
      if (roiPoints.value.length < 3) {
        return {
          valid: false,
          message: `Для зоны подсчёта укажите от 3 до 12 точек полигона (сейчас: ${roiPoints.value.length}).`,
        }
      }
      if (roiPoints.value.length > 12) {
        return {
          valid: false,
          message: 'Зона подсчёта может содержать не более 12 точек.',
        }
      }
      return { valid: true, message: null }
    }
    return { valid: true, message: null }
  })

  const roiPayload = computed(() => {
    if (roiMode.value === 'none' || !roiValidation.value.valid) {
      return null
    }
    const defaultName =
      roiMode.value === 'line' ? 'Контрольная линия' : 'Контрольная зона'
    return {
      type: roiMode.value,
      name: (roiName.value || '').trim() || defaultName,
      points: roiPoints.value.map((pt) => ({ x: pt.x, y: pt.y })),
    }
  })

  const canStartAnalysis = computed(() => {
    return Boolean(
      currentVideo.value &&
        selectedClasses.value.length > 0 &&
        roiValidation.value.valid &&
        !startingJob.value &&
        !uploadingVideo.value &&
        !loadingDemo.value
    )
  })

  const isCurrentJobRunning = computed(() => {
    const status = currentJob.value?.status
    return status === 'queued' || status === 'processing'
  })

  const previewUrl = computed(() => api.getPreviewUrl(currentVideo.value))

  function stopPolling() {
    if (pollTimer !== null) {
      clearTimeout(pollTimer)
      pollTimer = null
    }
    pollJobId = null
    isPolling.value = false
  }

  function scheduleNextPoll(jobId) {
    if (pollJobId !== jobId) return
    pollTimer = setTimeout(async () => {
      if (pollJobId !== jobId) return
      try {
        const detail = await api.getJob(jobId)
        if (pollJobId !== jobId) return
        currentJob.value = detail
        jobError.value = null
        syncJobSummaryFromDetail(detail)

        if (detail.status === 'queued' || detail.status === 'processing') {
          scheduleNextPoll(jobId)
        } else {
          stopPolling()
          await fetchJobs({ silent: true })
        }
      } catch (err) {
        if (pollJobId !== jobId) return
        jobError.value = api.formatApiError(err, 'Не удалось обновить статус задачи.')
        stopPolling()
      }
    }, POLL_INTERVAL_MS)
  }

  function startPolling(jobId) {
    stopPolling()
    if (!jobId) return
    pollJobId = jobId
    isPolling.value = true
    scheduleNextPoll(jobId)
  }

  function syncJobSummaryFromDetail(detail) {
    if (!detail?.id) return
    const idx = jobs.value.findIndex((item) => item.id === detail.id)
    const summaryPatch = {
      id: detail.id,
      video_id: detail.video_id,
      filename: detail.filename,
      is_demo: detail.is_demo,
      status: detail.status,
      progress: detail.progress,
      error_message: detail.error_message,
      created_at: detail.created_at,
      completed_at: detail.completed_at,
      total_frame_detections: detail.stats?.total_frame_detections ?? null,
      total_unique_tracks: detail.stats?.total_unique_tracks ?? null,
      roi_unique_count: detail.stats?.roi_unique_count ?? null,
      roi_type: detail.config?.roi?.type ?? null,
    }
    if (idx >= 0) {
      jobs.value[idx] = { ...jobs.value[idx], ...summaryPatch }
    } else {
      jobs.value.unshift(summaryPatch)
    }
  }

  async function checkHealth() {
    healthLoading.value = true
    try {
      const data = await api.getHealth()
      health.value = data
      backendOnline.value = data?.status === 'ok'
      healthError.value = null
    } catch (err) {
      health.value = null
      backendOnline.value = false
      healthError.value = api.formatApiError(err, 'Бэкенд недоступен.')
    } finally {
      healthLoading.value = false
    }
  }

  async function fetchClasses() {
    classesLoading.value = true
    try {
      const data = await api.getClassesConfig()
      if (data && Array.isArray(data.classes)) {
        classesConfig.value = data
        selectedClasses.value = data.classes.map((item) => item.key)
        if (typeof data.default_confidence === 'number') {
          confidence.value = data.default_confidence
        }
      }
    } catch {
      // Fallback defaults stay active when backend is offline
    } finally {
      classesLoading.value = false
    }
  }

  async function fetchJobs({ silent = false } = {}) {
    if (!silent) {
      jobsLoading.value = true
    }
    try {
      const list = await api.getJobs()
      jobs.value = Array.isArray(list) ? list : []
      jobsError.value = null
    } catch (err) {
      if (!silent) {
        jobsError.value = api.formatApiError(err, 'Не удалось загрузить историю задач.')
      }
    } finally {
      if (!silent) {
        jobsLoading.value = false
      }
    }
  }

  async function init() {
    await Promise.allSettled([checkHealth(), fetchClasses(), fetchJobs()])
  }

  function resetRoiPoints() {
    roiPoints.value = []
    roiClosed.value = false
  }

  function setRoiMode(mode) {
    roiMode.value = mode
    roiPoints.value = []
    roiClosed.value = false
    if (mode === 'line') {
      roiName.value = 'Контрольная линия'
    } else if (mode === 'zone') {
      roiName.value = 'Контрольная зона'
    }
  }

  function setRoiPoints(points, closed = false) {
    roiPoints.value = points
    roiClosed.value = closed
  }

  function clearRoi() {
    roiPoints.value = []
    roiClosed.value = false
  }

  function toggleClass(key) {
    const idx = selectedClasses.value.indexOf(key)
    if (idx >= 0) {
      selectedClasses.value.splice(idx, 1)
    } else {
      selectedClasses.value.push(key)
    }
  }

  function selectAllClasses() {
    selectedClasses.value = (classesConfig.value.classes || []).map((c) => c.key)
  }

  function selectDefaultClasses() {
    selectedClasses.value = [...(classesConfig.value.default_classes || [])]
  }

  function clearSelectedClasses() {
    selectedClasses.value = []
  }

  async function uploadVideoFile(file) {
    uploadError.value = null
    const check = validateVideoFile(file)
    if (!check.ok) {
      uploadError.value = check.error
      return false
    }

    uploadingVideo.value = true
    try {
      const video = await api.uploadVideo(file)
      currentVideo.value = video
      resetRoiPoints()
      backendOnline.value = true
      healthError.value = null
      return true
    } catch (err) {
      uploadError.value = api.formatApiError(err, 'Не удалось загрузить видеофайл.')
      return false
    } finally {
      uploadingVideo.value = false
    }
  }

  async function loadDemo() {
    uploadError.value = null
    loadingDemo.value = true
    try {
      const video = await api.loadDemoVideo()
      currentVideo.value = video
      resetRoiPoints()
      backendOnline.value = true
      healthError.value = null
      return true
    } catch (err) {
      uploadError.value = api.formatApiError(err, 'Не удалось загрузить демо-видео.')
      return false
    } finally {
      loadingDemo.value = false
    }
  }

  async function startAnalysis() {
    jobError.value = null
    exportError.value = null

    if (!currentVideo.value) {
      jobError.value = 'Сначала загрузите видео или выберите демо-видео.'
      return false
    }
    if (selectedClasses.value.length === 0) {
      jobError.value = 'Выберите хотя бы один класс объектов для распознавания.'
      return false
    }
    if (!roiValidation.value.valid) {
      jobError.value = roiValidation.value.message
      return false
    }

    const allClasses = (classesConfig.value.classes || []).map((item) => item.key)
    const classesToAnalyze = allClasses.length > 0 ? allClasses : [...selectedClasses.value]

    const payload = {
      video_id: currentVideo.value.id,
      classes: classesToAnalyze,
      confidence: Number(confidence.value),
      enable_tracking: Boolean(enableTracking.value),
      frame_stride: Number(frameStride.value),
      roi: roiPayload.value,
    }

    startingJob.value = true
    try {
      const created = await api.createJob(payload)
      const jobId = created?.id
      if (!jobId) {
        throw new Error('Сервер не вернул идентификатор созданной задачи.')
      }

      selectedJobId.value = jobId
      currentJob.value = created
      activeTab.value = 'results'
      syncJobSummaryFromDetail(created)

      if (created.status === 'queued' || created.status === 'processing') {
        startPolling(jobId)
      } else {
        stopPolling()
        await fetchJobs({ silent: true })
      }
      return true
    } catch (err) {
      jobError.value = api.formatApiError(err, 'Не удалось запустить анализ видео.')
      return false
    } finally {
      startingJob.value = false
    }
  }

  async function selectJob(jobId) {
    if (!jobId) return
    stopPolling()
    selectedJobId.value = jobId
    activeTab.value = 'results'
    jobLoading.value = true
    jobError.value = null
    exportError.value = null

    try {
      const detail = await api.getJob(jobId)
      currentJob.value = detail
      syncJobSummaryFromDetail(detail)
      if (detail.status === 'queued' || detail.status === 'processing') {
        startPolling(jobId)
      }
    } catch (err) {
      jobError.value = api.formatApiError(err, 'Не удалось загрузить детали задачи.')
      currentJob.value = null
    } finally {
      jobLoading.value = false
    }
  }

  async function removeJob(jobId) {
    if (!jobId) return false
    deletingJobId.value = jobId
    jobsError.value = null

    try {
      await api.deleteJob(jobId)
      jobs.value = jobs.value.filter((item) => item.id !== jobId)

      if (selectedJobId.value === jobId) {
        stopPolling()
        selectedJobId.value = null
        currentJob.value = null
        if (jobs.value.length > 0) {
          await selectJob(jobs.value[0].id)
        } else {
          activeTab.value = 'setup'
        }
      }
      return true
    } catch (err) {
      jobsError.value = api.formatApiError(err, 'Не удалось удалить задачу.')
      return false
    } finally {
      deletingJobId.value = null
    }
  }

  async function exportJob(jobId, format) {
    if (!jobId) return
    exportError.value = null
    exportingFormat.value = format
    try {
      await api.downloadJobExport(jobId, format)
    } catch (err) {
      exportError.value = api.formatApiError(
        err,
        `Не удалось скачать отчёт в формате ${String(format).toUpperCase()}.`
      )
    } finally {
      exportingFormat.value = null
    }
  }

  function openSetup() {
    activeTab.value = 'setup'
  }

  return {
    apiBase: api.apiBase,
    health,
    backendOnline,
    healthLoading,
    healthError,
    classesConfig,
    classesLoading,
    currentVideo,
    uploadingVideo,
    loadingDemo,
    uploadError,
    selectedClasses,
    confidence,
    enableTracking,
    frameStride,
    roiMode,
    roiName,
    roiPoints,
    roiClosed,
    jobs,
    jobsLoading,
    jobsError,
    selectedJobId,
    currentJob,
    jobLoading,
    startingJob,
    jobError,
    exportError,
    exportingFormat,
    deletingJobId,
    activeTab,
    isPolling,
    classColorMap,
    classLabelMap,
    roiValidation,
    roiPayload,
    canStartAnalysis,
    isCurrentJobRunning,
    previewUrl,
    init,
    checkHealth,
    fetchClasses,
    fetchJobs,
    uploadVideoFile,
    loadDemo,
    setRoiMode,
    setRoiPoints,
    clearRoi,
    toggleClass,
    selectAllClasses,
    selectDefaultClasses,
    clearSelectedClasses,
    startAnalysis,
    selectJob,
    removeJob,
    exportJob,
    stopPolling,
    openSetup,
  }
})
