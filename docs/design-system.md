# Дизайн-система «Сервис видеоаналитики»

Компактная спецификация для редизайна Nuxt 4 SPA + Vuetify 3 + Apache ECharts (`frontend/`).
Функциональность, Pinia store и API-контракт не меняются.

---

## 1. Визуальная концепция

**Направление:** архитектурный светлый минимализм с элементами матового стекла и редакционной типографикой.

- **Правило 95 / 5:** 95% интерфейса — нейтральная светло-каменная и графитовая палитра; один сдержанный акцентный цвет (глубокий тил `#0F766E`) — только для прогресса, фокуса, ROI и ключевых серий графиков.
- **Контраст под проектор:** весь основной, вторичный текст и статусные чипы имеют контраст **≥ 4.5:1** (текст от `5.4:1` до `18.7:1`), чтобы слайды и живой стенд читались при ярком свете на защите.
- **Матовое стекло (`backdrop-filter`):** применяется дозированно — в верхней шапке, липкой панели запуска и бейджах поверх Canvas/видео.
- **Редакционная структура:** нумерация шагов и блоков (`01`, `02`, `03`), тонкие 1px-линии, капсульные кнопки (`pill`), крупные табличные цифры в KPI.
- **Медиа-контраст:** светлое полотно вокруг + глубокие графитовые окна (`#111214`) для видеоплеера и Canvas ROI.

---

## 2. Цветовые токены (CSS-переменные и Vuetify 3)

### 2.1 CSS-переменные (`app/assets/styles/main.css`)

```css
:root {
  /* Фоны и поверхности */
  --va-bg-canvas: #F2F3F4;         /* Светлый архитектурный каменный фон страницы */
  --va-bg-surface: #FFFFFF;        /* Основные карточки и рабочие блоки */
  --va-bg-subtle: #EAECEF;         /* Вложенные подложки, dropzone, неактивные пилюли */
  --va-bg-drawer: #F7F8F9;         /* Боковая шторка истории */
  --va-bg-media: #111214;          /* Рамка видеоплеера и Canvas ROI */

  /* Матовое стекло */
  --va-glass-bg: rgba(255, 255, 255, 0.78);
  --va-glass-strong: rgba(255, 255, 255, 0.88);
  --va-glass-dark: rgba(17, 18, 20, 0.72);
  --va-glass-border: rgba(17, 18, 20, 0.08);
  --va-glass-highlight: rgba(255, 255, 255, 0.75);
  --va-glass-blur: 16px;
  --va-glass-blur-strong: 20px;

  /* Границы (1px-архитектура) */
  --va-border-subtle: #E4E6EA;     /* Карточки, таблицы, разделители */
  --va-border-strong: #C9CED6;     /* Контурные кнопки, инпуты, hover, dropzone */
  --va-border-dark: #111214;       /* Активные рамки и фокус */

  /* Текст (проверено на контраст >= 4.5:1) */
  --va-text-primary: #111214;      /* Контраст ~18.7:1 на #FFF, ~16.9:1 на #F2F3F4 */
  --va-text-secondary: #4B5563;    /* Контраст ~7.5:1 на #FFF, ~6.8:1 на #F2F3F4 */
  --va-text-muted: #5C6470;        /* Контраст ~6.0:1 на #FFF, ~5.4:1 на #F2F3F4 */
  --va-text-inverse: #FFFFFF;

  /* Главный CTA и акцент */
  --va-cta-bg: #111214;            /* Главная капсульная кнопка */
  --va-cta-hover: #23262B;
  --va-accent: #0F766E;            /* Тил: контраст ~5.47:1 на #FFF, ~4.9:1 на #F2F3F4 */
  --va-accent-hover: #115E59;
  --va-accent-bright: #0D9488;     /* Линии графиков и ROI на тёмном кадре */
  --va-accent-soft: #E6F4F1;       /* Мягкая тиловая подложка */
  --va-accent-border: #B2DFD8;

  /* Статусы (контраст текста на подложке >= 4.9:1 под проектор) */
  --va-success-text: #166534;      /* 6.3:1 на #DCFCE7 */
  --va-success-bg: #DCFCE7;
  --va-success-border: #BBF7D0;

  --va-warning-text: #92400E;      /* 6.6:1 на #FEF3C7 */
  --va-warning-bg: #FEF3C7;
  --va-warning-border: #FDE68A;

  --va-error-text: #991B1B;        /* 6.9:1 на #FEE2E2 */
  --va-error-bg: #FEE2E2;
  --va-error-border: #FECACA;

  --va-info-text: #0F766E;         /* 4.9:1 на #E6F4F1 */
  --va-info-bg: #E6F4F1;
  --va-info-border: #B2DFD8;

  /* Радиусы */
  --va-radius-card: 20px;
  --va-radius-media: 14px;
  --va-radius-input: 12px;
  --va-radius-pill: 9999px;

  /* Скульптурные мягкие тени (вместо дефолтных теней Material) */
  --va-shadow-card: 0 1px 2px rgba(17, 18, 20, 0.04), 0 8px 24px rgba(17, 18, 20, 0.03);
  --va-shadow-hover: 0 2px 6px rgba(17, 18, 20, 0.06), 0 12px 28px rgba(17, 18, 20, 0.06);
  --va-shadow-glass: 0 12px 32px rgba(17, 18, 20, 0.09), inset 0 1px 0 rgba(255, 255, 255, 0.8);
  --va-shadow-media: 0 14px 36px rgba(17, 18, 20, 0.14);
}
```

### 2.2 Конфигурация темы и дефолтов Vuetify 3 (`app/plugins/vuetify.js`)

```js
const minimalAnalyticsTheme = {
  dark: false,
  colors: {
    background: '#F2F3F4',
    surface: '#FFFFFF',
    'surface-variant': '#EAECEF',
    'on-background': '#111214',
    'on-surface': '#111214',
    'on-surface-variant': '#4B5563',
    primary: '#111214',          // Глубокий чёрный для главных CTA и активных пилюль
    'primary-darken-1': '#23262B',
    accent: '#0F766E',           // Сдержанный тил для прогресса, слайдера, свитчей
    secondary: '#4B5563',
    success: '#166534',
    warning: '#92400E',
    error: '#991B1B',
    info: '#0F766E',
  },
}
```

Рекомендуемые `defaults` в `createVuetify`:
- `VAppBar`: `{ flat: true, elevation: 0, height: 68 }`
- `VNavigationDrawer`: `{ elevation: 0 }`
- `VCard`: `{ elevation: 0, rounded: 'xl' }` (соответствует `20px` через CSS-переопределение `.analytics-card`)
- `VBtn`: `{ elevation: 0, rounded: 'pill', style: 'text-transform: none; letter-spacing: -0.01em; font-weight: 500;' }`
- `VBtnToggle`: `{ rounded: 'pill', density: 'compact', divided: false }`
- `VChip`: `{ rounded: 'pill' }`
- `VAlert`: `{ rounded: 'lg', variant: 'tonal' }`
- `VTextField` / `VSelect`: `{ variant: 'outlined', density: 'compact', rounded: 'lg', color: 'primary' }`
- `VSlider` / `VSwitch` / `VProgressLinear`: `{ color: 'accent' }`

> **Важно:** `primary` теперь чёрный `#111214`. Для прогресс-баров, слайдера, переключателей (`v-switch`) и активного бейджа очереди использовать `color="accent"` (`#0F766E`).

---

## 3. Типографика

### 3.1 Шрифтовая пара (поддержка кириллицы + офлайн-фолбэк)

- **Основной (заголовки, UI, KPI):** `Manrope` (`400, 500, 600, 700, 800`) — чистый геометрический гротеск с качественной кириллицей и табличными цифрами.
- **Моноширинный (номера секций `01`, координаты `[0..1]`, FPS, Track ID, таймкоды):** `JetBrains Mono` (`400, 500, 600`).

Подключение в `frontend/nuxt.config.js` (`app.head.link`):
```js
link: [
  { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
  { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' },
  {
    rel: 'stylesheet',
    href: 'https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Manrope:wght@400;500;600;700;800&display=swap',
  },
]
```

Фолбэк-стек (если на защите нет интернета):
```css
--va-font-sans: 'Manrope', 'Segoe UI', system-ui, -apple-system, sans-serif;
--va-font-mono: 'JetBrains Mono', ui-monospace, 'Cascadia Mono', Consolas, monospace;
```

### 3.2 Иерархия размеров

| Роль | Шрифт | Размер | Вес | Межстрочный | Трекинг / свойства |
|---|---|---|---|---|---|
| KPI-значение (главное) | `Manrope` | `2rem` (32px) | `700` | `1.1` | `-0.03em`, `tabular-nums` |
| Заголовок задачи / экрана | `Manrope` | `1.25rem` (20px) | `700` | `1.25` | `-0.02em` |
| Заголовок секции (`.section-title`) | `Manrope` | `1rem` (16px) | `600` | `1.3` | `-0.015em` |
| Название приложения в шапке | `Manrope` | `0.95rem` (15px) | `700` | `1.2` | `-0.01em` |
| Основной текст / кнопки | `Manrope` | `0.875rem` (14px) | `500` / `400` | `1.45` | `0` |
| Мелкие подписи / мета | `Manrope` | `0.75rem` (12px) | `500` | `1.35` | `0` |
| Редакционный микро-лейбл (над KPI, thead) | `Manrope` | `0.6875rem` (11px) | `600` | `1.2` | `+0.06em`, `uppercase` |
| Индекс секции (`01`, `02`, `03`) и координаты | `JetBrains Mono` | `0.75rem` (12px) | `600` | `1` | `+0.04em`, `tabular-nums` |

**Обязательное правило:** все числа (KPI, таблицы, FPS, порог, прогресс `%`, таймкоды, Track ID) — `font-variant-numeric: tabular-nums`.

---

## 4. Сетка, отступы, радиусы и тени

- **Максимальная ширина контейнера:** `1480px` (`v-container` с `class="pa-4 pa-md-6 mx-auto"`).
- **Ритм отступов:** шаг `4px`. Внутри основных карточек `24px` (`pa-6` на десктопе, `pa-4` на мобильных); между карточками `16px–20px` (`ga-4` / `ga-5`).
- **Разделители:** тонкие линии `1px solid var(--va-border-subtle)` без жирных рамок и цветных полос.
- **Кнопки:**
  - **Главное действие (CTA):** чёрная капсула `background: #111214`, `color: #FFFFFF`, `border-radius: 9999px`, `height: 40–44px`, `padding: 0 22px`. Disabled: `#D6D9DF` с текстом `#5C6470` (без мутной прозрачности).
  - **Вторичное действие:** контурная капсула `background: transparent` или `#FFFFFF`, `border: 1px solid #C9CED6`, `color: #111214`, hover `border-color: #111214`, `background: #F7F8F9`.
  - **Текстовые микро-действия** («По умолчанию», «Все», «Сброс»): `variant="text"`, `color="secondary"`, hover `#111214`.
- **Радиусы:** карточки `20px`, вложенные блоки и dropzone `14px`, видео/Canvas `14px`, инпуты `12px`, кнопки/чипы/переключатели `9999px` (pill).
- **Тени:** дефолтный `elevation` Vuetify везде `0`. Вместо него только `--va-shadow-card` (едва заметная архитектурная глубина) и `--va-shadow-glass` на липкой панели.

---

## 5. Правила оформления блоков

### 5.1 Верхняя стеклянная шапка (`app.vue` → `v-app-bar`)
- **Поверхность:** `background: var(--va-glass-bg)`, `backdrop-filter: blur(16px)`, нижняя граница `1px solid var(--va-border-subtle)`. Высота `68px`.
- **Бренд слева:** вместо синего квадрата `v-avatar color="primary"` — монохромный тёмный бейдж `34×34px` (`#111214`, `border-radius: 10px`) с белой тонкой иконкой `mdi-cctv` (18px) или лаконичная точка-индикатор. Подзаголовок `12px`, `color: var(--va-text-muted)`.
- **Переключатель вкладок по центру/справа:** сегментированная капсула в подложке `#EAECEF` (`padding: 3px`, `border-radius: 9999px`, без `divided`): активная вкладка — белая пилюля `#FFFFFF` с текстом `#111214` и тонкой тенью `0 1px 3px rgba(17,18,20,0.08)`; неактивная — прозрачная с текстом `#4B5563`.
- **Чип статуса сервера:** капсула с точкой `7px` вместо тяжёлой иконки. При онлайне — `.status-chip--success` (`#166534` на `#DCFCE7`, граница `#BBF7D0`, текст `Сервер готов · yolo11n`).

### 5.2 Карточки «01 · Видео» и «02 · Параметры» (`VideoUploadPanel.vue`)
- **Заголовок секции:** вместо синего кружка с цифрой `1` — редакционный моноширинный индекс `01` (`JetBrains Mono`, `12px`, `#5C6470`, `border: 1px solid #E4E6EA`, `border-radius: 9999px`, `padding: 3px 9px`, фон `#F7F8F9`) + название секции `16px / 600` + тонкая линия-разделитель под шапкой или чистый отступ `16px`.
- **Dropzone загрузки:** фон `#F7F8F9`, граница `1px dashed #C9CED6`, `border-radius: 14px`, при dragover/hover — граница `#0F766E`, фон `#E6F4F1`. Иконка облака монохромная `#111214` (28px).
  - Кнопка **«Загрузить демо-видео»** — главная чёрная pill CTA (`#111214`).
  - Кнопка **«Выбрать видеофайл»** — контурная pill (`border: 1px solid #C9CED6`, текст `#111214`).
- **Блок загруженного видео (`.analytics-subcard`):** фон `#F7F8F9`, `1px solid #E4E6EA`, `border-radius: 14px`. Мета-параметры (`1280×720`, `30.0 FPS`, кадры, длительность) в `JetBrains Mono` (`11.5px`) внутри лёгких контурных pill-чипов.
- **Чипы классов объектов:**
  - Невыбранный: белый фон, `1px solid #D6D9DF`, текст `#4B5563`, цветная точка `8px`.
  - Выбранный: глубокий чёрный `#111214`, текст `#FFFFFF`, цветная точка с тонким белым кольцом `0 0 0 1.5px rgba(255,255,255,0.65)`.
- **Порог уверенности, ByteTrack, шаг кадров:** слайдер и `v-switch` — цвет `accent` (`#0F766E`); бейдж значения порога `0,35` — `JetBrains Mono`, `#0F766E` на `#E6F4F1`; переключатель шага (`×1`, `×2`, `×3`) — компактная сегментированная капсула в подложке `#EAECEF`.

### 5.3 Canvas-блок ROI (`RoiCanvasEditor.vue`)
- **Шапка блока:** индекс `03` + «Линия и зона подсчёта (ROI)» + сегментированная капсула режимов (`Без зоны` / `Линия` / `Зона`) в стиле вкладок шапки.
- **Окно превью (`.roi-canvas-shell`):** тёмная графитовая рама `#111214`, `border-radius: 14px`, `border: 1px solid rgba(17,18,20,0.12)`, тень `--va-shadow-media`. Пустое состояние — светло-каменная рамка `#F7F8F9` с `1px dashed #C9CED6` и спокойной иконкой `#5C6470`.
- **Цвета оверлея на Canvas (`drawCanvas`):**
  - Вместо синего `#2563EB` — акцентный тил **`#0D9488`** с белым ореолом `rgba(255,255,255,0.92)` для читаемости на любом видео.
  - Заливка замкнутой зоны: `rgba(13, 148, 136, 0.22)`.
  - Стрелка направления линии: `#F59E0B` (хорошо видна на тёмном и светлом видео).
  - Маркеры вершин: `#111214` с белой обводкой `2.5px` (при замыкании первой вершины — `#16A34A`).
  - Бейдж названия линии/зоны на кадре: капсула (`border-radius: 999px`), тёмное стекло `rgba(17, 18, 20, 0.78)` с тонкой светлой обводкой `1px solid rgba(255,255,255,0.22)` и белым шрифтом `Manrope 600 12px`.
- **Координаты `[0..1]`:** моноширинные пилюли (`JetBrains Mono`, фон `#F7F8F9`, граница `1px solid #E4E6EA`, текст `#111214`).
- **Кнопки управления ROI:** «Замкнуть» — тиловая tonal pill (`#0F766E` на `#E6F4F1`), «Назад» — контурная pill, «Очистить» — контурная с hover в `#991B1B`.

### 5.4 Липкая стеклянная панель запуска (`app.vue` → `.sticky-launch-bar`)
- **Геометрия:** `position: sticky; bottom: 16px; z-index: 20; border-radius: 20px` (или `9999px` на широком экране, если в одну строку; безопаснее `20px`, чтобы корректно переносилась на узких экранах и при `v-alert` ошибке).
- **Стекло:** `background: var(--va-glass-strong)` (`rgba(255, 255, 255, 0.86)`), `backdrop-filter: blur(20px) saturate(140%)`, `border: 1px solid rgba(17, 18, 20, 0.10)`, `box-shadow: var(--va-shadow-glass)`.
- **Содержимое:** слева — имя файла (`14px / 600`) и строка параметров в `JetBrains Mono` / `tabular-nums` (`12px`, `#4B5563`); справа — короткая подсказка (если кнопка неактивна) и крупная **чёрная капсульная кнопка CTA** «Запустить анализ видео» (`#111214`, `height: 44px`, `padding: 0 24px`).

### 5.5 4 KPI-карточки (`AnalyticsDashboard.vue`)
- **Каркас:** `background: #FFFFFF`, `border: 1px solid #E4E6EA`, `border-radius: 20px`, `padding: 20px`, `box-shadow: var(--va-shadow-card)`. Hover: граница `#C9CED6`, тень `--va-shadow-hover`.
- **Верхняя строка:** слева — редакционный микро-лейбл (`11px`, `uppercase`, `letter-spacing: 0.06em`, `color: #5C6470`) с префиксом `01`..`04` в `JetBrains Mono`; справа — строгая монохромная иконка `18px` в лёгком круглом/скруглённом контуре `32×32px` (`background: #F7F8F9`, `border: 1px solid #E4E6EA`, `color: #111214`). Никаких разноцветных Material-кружков.
- **Цифра (`.kpi-value`):** `Manrope`, `2rem` (32px), `weight: 700`, `color: #111214`, `letter-spacing: -0.03em`, `tabular-nums`. У главной акцентной метрики (например, «Уникальные объекты» при включённом трекинге или прогресс `%`) допускается тонкая нижняя/верхняя 2px-метка цвета `#0F766E`, но сама цифра остаётся `#111214` для максимального контраста.
- **Нижняя строка:** пояснение `12px`, `color: #4B5563`, `tabular-nums`. Для ROI-линии — чипы `Вход` (`#166534` на `#DCFCE7`) и `Выход` (`#92400E` на `#FEF3C7`).

### 5.6 Палитра и стиль 2 графиков Apache ECharts (`AnalyticsDashboard.vue`, `EChartBox.vue`)
- **Карточка графика:** белая архитектурная карточка `20px`, в шапке — заголовок + подзаголовок и сегментированный pill-переключатель метрик (График 1) или тиловый `v-switch` «По классам» (График 2).
- **Общие настройки ECharts:**
  - `textStyle: { fontFamily: 'Manrope, Segoe UI, sans-serif', color: '#111214' }`
  - **Сетка (`splitLine`):** `lineStyle: { color: '#E4E6EA', type: 'dashed' }`
  - **Оси (`axisLine`):** `lineStyle: { color: '#C9CED6' }`; `axisTick: { show: false }`
  - **Подписи осей (`axisLabel`):** `color: '#4B5563'`, `fontSize: 12` (контраст ≥ 7:1 на белом!)
  - **Tooltip:** `backgroundColor: 'rgba(17, 18, 20, 0.92)'`, `borderColor: 'rgba(255,255,255,0.12)'`, `borderWidth: 1`, `borderRadius: 12`, `padding: [10, 14]`, `textStyle: { color: '#FFFFFF', fontSize: 12 }`.
- **График 1 (Столбчатая диаграмма по классам):**
  - Столбцы `barMaxWidth: 40`, верхнее скругление `[8, 8, 2, 2]`.
  - Подписи значений сверху: `color: '#111214'`, `fontWeight: 700`, `fontSize: 12`.
  - **Цвета столбцов:** использовать приглушённую архитектурную палитру классов (или привязать единый маппинг на фронтенде, чтобы цвета были согласованы с точками и при этом без кислотного «светофора»):
    - `car` (Автомобиль): `#111214` (графит)
    - `person` (Пешеход): `#0F766E` (архитектурный тил — главный акцент)
    - `truck` (Грузовик): `#64748B` (холодный сланец)
    - `bus` (Автобус): `#334155` (тёмный сланец)
    - `bicycle` (Велосипед): `#0D9488` (светлый тил)
    - `motorcycle` (Мотоцикл): `#92400E` (тёплая охра)
    - `traffic_light` (Светофор): `#991B1B` (приглушённый терракотово-красный)
  - > Если важно 1-в-1 совпадение с цветами рамок, уже вшитыми в размеченное видео бэкендом (`backend/config/classes.json`), оставить цвета из `row.color` на точках классов, а столбцы Графика 1 сделать в едином спокойном цвете `#0F766E` (hover `#111214`) — тогда визуального шума станет в разы меньше, а ось X и так подписана классами. **Рекомендация:** одноцветные тиловые столбцы `#0F766E` в режиме одной метрики (95/5 монохром) + цветные точки в легенде/таблице для сверки с видео.
- **График 2 (Динамика по секундам):**
  - Серия «Обнаружения (всего)»: линия `#0F766E` (`width: 2.5`, `smooth: 0.3`), градиентная заливка от `rgba(15, 118, 110, 0.20)` к `rgba(15, 118, 110, 0.01)`.
  - Серия «Активные треки»: линия `#111214` (`width: 2`, `smooth: 0.3`), без заливки.
  - Серия «Накопл. ROI» (правая ось Y): ступенчатая пунктирная линия `#92400E` (`width: 2`, `type: 'dashed'`), подписи правой оси `#92400E`.
  - Режим «По классам»: тонкие линии `width: 2`, `areaStyle: { opacity: 0.08 }`, с палитрой классов выше.

### 5.7 Шапка результата, прогресс и видеоплеер (`JobResultView.vue`)
- **Шапка задачи:** имя файла `20px / 700`, рядом капсульный статус (`Готово` — `#166534` на `#DCFCE7`). Мета-строка в `JetBrains Mono` / `tabular-nums`. Кнопки «Экспорт JSON» и «Экспорт CSV» — контурные капсулы; «Новый анализ» — чёрная pill CTA.
- **Блок прогресса:** крупный процент `32px / 700` цвета `#0F766E` (как акцентная цифра в референсе `97%`), тонкий плоский прогресс-бар `height: 8`, `rounded="pill"`, без `striped`, цвет `#0F766E`, подложка `#E6F4F1`.
- **Видеоплеер (`.video-player-frame`):** тёмная рамка `#111214`, `border-radius: 14px`, тень `--va-shadow-media`. Ссылка «Открыть видео отдельно» — контурная мини-капсула.

### 5.8 Таблицы (`AnalyticsDashboard.vue`)
- **Сводка по классам (`v-table`) и детальная таблица треков (`v-data-table`):**
  - Заголовки (`th`): `11px`, `uppercase`, `letter-spacing: 0.06em`, `font-weight: 600`, `color: #5C6470`, нижняя граница `1px solid #E4E6EA`, без серой заливки шапки.
  - Строки (`td`): `13.5px`, `color: #111214`, `border-bottom: 1px solid #EEF0F3`, hover строки `#F7F8F9`, без «зебры».
  - Числа, Track ID (`#12`), секунды и проценты — `JetBrains Mono` или `Manrope` с `tabular-nums`.
  - Уверенность (`avg_confidence`) — аккуратная монохромная или тиловая мини-пилюля (`#0F766E` на `#E6F4F1`).
  - Аккордеон треков (`v-expansion-panel`): та же карточка `20px` с `1px solid #E4E6EA` и монохромной иконкой.

### 5.9 Шторка истории задач (`JobHistoryDrawer.vue`)
- **Поверхность:** `background: var(--va-bg-drawer)` (`#F7F8F9`), правая граница `1px solid #E4E6EA`, ширина `312px`.
- **Заголовок:** «История задач» + моноширинный счётчик в капсуле (`#EAECEF`, текст `#111214`).
- **Кнопка «Новый анализ»:** на всю ширину, чёрная капсула `#111214` (`height: 40px`).
- **Карточка задачи (`.job-list-item`):**
  - Обычная: прозрачная / `#FFFFFF` с `border: 1px solid transparent`, `border-radius: 14px`, hover — `background: #FFFFFF`, `border-color: #E4E6EA`.
  - Активная (`.job-list-item--active`): `background: #FFFFFF`, `border: 1px solid #111214` (или тонкий левый акцент `box-shadow: inset 3px 0 0 #0F766E, 0 2px 10px rgba(17,18,20,0.05)` + `border-color: #B2DFD8`). Выбрана **белая карточка + левая 3px тиловая метка `#0F766E` + мягкая тень** — сразу видна на проекторе и не «кричит» цветом.
  - Прогресс в списке: тонкая полоска `height: 3px`, `color="accent"`.
  - Модальное окно удаления: белая карточка `20px`, `border: 1px solid #E4E6EA`, контурная pill «Отмена» + красная pill «Удалить» (`#991B1B`).

---

## 6. Чеклист внедрения для Frontend Developer

1. `frontend/nuxt.config.js` — подключить Google Fonts (`Manrope` + `JetBrains Mono`) в `app.head.link`.
2. `frontend/app/plugins/vuetify.js` — заменить `lightAnalyticsTheme` на `minimalAnalyticsTheme`, добавить `accent: '#0F766E'`, выставить `rounded: 'pill'` для `VBtn`/`VChip` и `elevation: 0`.
3. `frontend/app/assets/styles/main.css` — добавить `:root`-токены, переопределить `.analytics-card`, `.kpi-card`, `.sticky-launch-bar`, `.status-chip--success`, `.job-list-item--active`, добавить классы `.section-index` (нумерация `01/02/03`) и `.segmented-pill`.
4. `frontend/app/app.vue` — перевести шапку на матовое стекло, оформить сегментированный pill-переключатель вкладок и стеклянную липкую панель запуска.
5. `frontend/app/components/VideoUploadPanel.vue` и `RoiCanvasEditor.vue` — заменить цветные кружки шагов на моноширинные индексы `01/02/03`, перевести слайдер/свитч на `accent`, обновить цвета оверлея Canvas (`#0D9488`, тёмно-стеклянный бейдж).
6. `frontend/app/components/JobResultView.vue`, `AnalyticsDashboard.vue`, `JobHistoryDrawer.vue` — обновить KPI-карточки, опции ECharts, таблицы, прогресс-бар и активное состояние в шторке.
