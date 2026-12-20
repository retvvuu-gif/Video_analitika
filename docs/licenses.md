# Анализ лицензий моделей, библиотек и демо-данных

В соответствии с требованиями задания 5.6 перед перспективным практическим применением выполнена проверка лицензий всех используемых компонентов.

## 1. Сводная таблица лицензий стека

| Компонент | Назначение в проекте | Лицензия | Источник |
|---|---|---|---|
| **Ultralytics (`ultralytics` + `yolo11n.pt`)** | Детекция объектов YOLO11 и встроенный трекер ByteTrack | **AGPL-3.0** (или коммерческая Ultralytics Enterprise) | [LICENSE](https://github.com/ultralytics/ultralytics/blob/main/LICENSE), [YOLO11 Docs](https://docs.ultralytics.com/models/yolo11/) |
| **ByteTrack (оригинальный)** | Алгоритм межкадрового трекинга (для сравнения) | **MIT** | [FoundationVision/ByteTrack LICENSE](https://github.com/FoundationVision/ByteTrack/blob/main/LICENSE) |
| **OpenCV (`opencv-python`)** | Чтение кадров, геометрия, отрисовка рамок | **Apache-2.0** (обёртка `opencv-python` под MIT) | [opencv.org/license](https://opencv.org/license/) |
| **FFmpeg (`libx264`)** | Перекодирование выходного видео в H.264 для браузера | Ядро **LGPL-2.1+**, сборка с `libx264` (**GPL-2.0+**) | [ffmpeg.org/legal.html](https://ffmpeg.org/legal.html) |
| **FastAPI** | Backend REST API | **MIT** | [tiangolo/fastapi](https://github.com/fastapi/fastapi/blob/master/LICENSE) |
| **SQLAlchemy** | ORM и работа с БД (SQLite / PostgreSQL) | **MIT** | [sqlalchemy/sqlalchemy](https://github.com/sqlalchemy/sqlalchemy/blob/main/LICENSE) |
| **Pydantic** | Валидация схем данных и конфигурации | **MIT** | [pydantic/pydantic](https://github.com/pydantic/pydantic/blob/main/LICENSE) |
| **Nuxt 4** | Frontend-фреймворк (SPA) | **MIT** | [nuxt/nuxt](https://github.com/nuxt/nuxt/blob/main/LICENSE) |
| **Vuetify 3** | UI-компоненты интерфейса | **MIT** | [vuetifyjs/vuetify](https://github.com/vuetifyjs/vuetify/blob/master/LICENSE.md) |
| **Pinia** | Управление состоянием на клиенте | **MIT** | [vuejs/pinia](https://github.com/vuejs/pinia/blob/main/LICENSE) |
| **Apache ECharts** | Интерактивные графики аналитики | **Apache-2.0** | [apache/echarts](https://github.com/apache/echarts/blob/master/LICENSE) |
| **Демо-видео (`traffic_demo.mp4`)** | Тестовый ролик городского перекрёстка (Coverr / ISO Republic) | **CC0 (Public Domain)** | [ISO Republic](https://isorepublic.com/video/busy-city-intersection-video/) |

## 2. Ключевые риски и ограничения для практического внедрения

1. **AGPL-3.0 у Ultralytics (главный юридический фактор):**
   - Для учебного прототипа и открытого ПО использование `ultralytics` и весов `yolo11n.pt` полностью допустимо.
   - При промышленном или муниципальном развёртывании с сетевым доступом пользователей AGPL-3.0 обязывает открывать исходный код сервиса под AGPL-3.0.
   - Если требуется закрытый контур без раскрытия кода, нужно либо приобрести **Ultralytics Enterprise License**, либо перейти на модели с пермиссивными лицензиями (например, Apache-2.0: RT-DETR, YOLOX, OpenCV Zoo / ONNX Runtime + отдельный MIT ByteTrack).

2. **GPL-2.0 при использовании FFmpeg с `libx264`:**
   - В прототипе `ffmpeg` вызывается как отдельный внешний процесс, поэтому исходный код самого сервиса не становится GPL.
   - При тиражировании готового Docker-образа или дистрибутива с `libx264` необходимо соблюдать требования GPL-2.0 (сопровождение текстом лицензии и исходников FFmpeg/x264) либо использовать LGPL-сборку FFmpeg с кодеками VP9 / OpenH264.

3. **Персональные данные (152-ФЗ):**
   - Открытая лицензия на тестовый ролик не заменяет правовых оснований для обработки реальных записей с городских камер.
   - В реальной эксплуатации для лиц пешеходов и госномеров автомобилей необходимо предусмотреть обезличивание (размытие) и правовое основание обработки.

4. **MIT / Apache-2.0 и сопровождение:**
   - Остальной стек (FastAPI, SQLAlchemy, Pydantic, OpenCV, Nuxt, Vuetify, Pinia, ECharts) дружелюбен к коммерческому и муниципальному применению при сохранении уведомлений об авторских правах (и `NOTICE` для Apache-2.0).
   - Открытые библиотеки поставляются без гарантий SLA, поэтому для эксплуатации нужно планировать внутреннюю поддержку и обновления безопасности.
