import type {
  ClassesConfig,
  FileValidationResult,
  JobStatus,
  RoiDirectionMeta,
  RoiType,
  StatusMeta,
} from '~/types/analytics'

export const ALLOWED_VIDEO_EXTENSIONS: readonly string[] = [
  '.mp4',
  '.avi',
  '.mov',
  '.mkv',
  '.webm',
]
export const MAX_VIDEO_SIZE_MB = 200
export const MAX_VIDEO_SIZE_BYTES = MAX_VIDEO_SIZE_MB * 1024 * 1024

export const FALLBACK_CLASSES_CONFIG: ClassesConfig = {
  default_confidence: 0.35,
  default_classes: ['car', 'truck', 'bus', 'motorcycle', 'person', 'bicycle'],
  classes: [
    { id: 2, key: 'car', label: 'Автомобиль', color: '#2563EB' },
    { id: 7, key: 'truck', label: 'Грузовик', color: '#D97706' },
    { id: 5, key: 'bus', label: 'Автобус', color: '#7C3AED' },
    { id: 3, key: 'motorcycle', label: 'Мотоцикл', color: '#DB2777' },
    { id: 0, key: 'person', label: 'Пешеход', color: '#16A34A' },
    { id: 1, key: 'bicycle', label: 'Велосипед', color: '#0891B2' },
    { id: 9, key: 'traffic_light', label: 'Светофор', color: '#DC2626' },
  ],
}

export function validateVideoFile(file: File | null | undefined): FileValidationResult {
  if (!file) {
    return { ok: false, error: 'Выберите видеофайл для загрузки.' }
  }

  const name = (file.name || '').toLowerCase()
  const hasAllowedExt = ALLOWED_VIDEO_EXTENSIONS.some((ext) => name.endsWith(ext))
  if (!hasAllowedExt) {
    return {
      ok: false,
      error: `Неподдерживаемый формат файла. Допустимые форматы: ${ALLOWED_VIDEO_EXTENSIONS.join(', ')}.`,
    }
  }

  if (file.size > MAX_VIDEO_SIZE_BYTES) {
    return {
      ok: false,
      error: `Размер файла превышает ${MAX_VIDEO_SIZE_MB} МБ. Выберите видео меньшего размера.`,
    }
  }

  return { ok: true, error: null }
}

export function formatNumber(value: number | string | null | undefined, digits = 0): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—'
  }
  return new Intl.NumberFormat('ru-RU', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Number(value))
}

export function formatPercent(value: number | string | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return '—'
  }
  return `${Math.round(Number(value) * 100)}%`
}

export function formatDuration(seconds: number | string | null | undefined): string {
  if (seconds === null || seconds === undefined || Number.isNaN(Number(seconds))) {
    return '—'
  }
  const total = Math.max(0, Number(seconds))
  if (total < 60) {
    return `${total.toFixed(1)} с`
  }
  const mins = Math.floor(total / 60)
  const secs = Math.round(total % 60)
  return `${mins} мин ${String(secs).padStart(2, '0')} с`
}

export function formatSeconds(seconds: number | string | null | undefined): string {
  if (seconds === null || seconds === undefined || Number.isNaN(Number(seconds))) {
    return '—'
  }
  return `${Number(seconds).toFixed(1)} с`
}

export function formatDateTime(isoString: string | null | undefined): string {
  if (!isoString) return '—'
  const date = new Date(isoString)
  if (Number.isNaN(date.getTime())) return isoString
  return new Intl.DateTimeFormat('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

export function getJobStatusMeta(status: JobStatus | string | null | undefined): StatusMeta {
  switch (status) {
    case 'queued':
      return { label: 'В очереди', color: 'info', icon: 'mdi-clock-outline' }
    case 'processing':
      return { label: 'Обработка', color: 'warning', icon: 'mdi-progress-clock' }
    case 'completed':
      return { label: 'Готово', color: 'success', icon: 'mdi-check-circle-outline' }
    case 'failed':
      return { label: 'Ошибка', color: 'error', icon: 'mdi-alert-circle-outline' }
    default:
      return { label: status || 'Неизвестно', color: 'secondary', icon: 'mdi-help-circle-outline' }
  }
}

export function getRoiTypeLabel(roiType: RoiType | null | undefined): string {
  if (roiType === 'line') return 'Линия'
  if (roiType === 'zone') return 'Зона'
  return 'Без зоны'
}

export function getRoiDirectionMeta(
  direction: string | null | undefined,
  crossedRoi: boolean,
  roiType: RoiType | null | undefined
): RoiDirectionMeta {
  if (!crossedRoi) {
    return { label: 'Нет', color: 'default' }
  }
  if (direction === 'in') {
    return { label: 'Вход', color: 'success' }
  }
  if (direction === 'out') {
    return { label: 'Выход', color: 'warning' }
  }
  if (roiType === 'zone') {
    return { label: 'В зоне', color: 'primary' }
  }
  return { label: 'Да', color: 'primary' }
}

export function clampNormalized(value: number): number {
  return Math.min(1, Math.max(0, Number(Number(value).toFixed(4))))
}
