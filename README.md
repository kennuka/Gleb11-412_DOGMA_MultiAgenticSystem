# DOGMA Agents

Мультиагентный консультант по новостройкам застройщика [DOGMA](https://dogma.ru). Вы
пишете «подбери двушку в Самолёте до 9 млн и посчитай ипотеку с взносом 20%», а команда
агентов (LangGraph) понимает запрос, ищет реальные квартиры в каталоге, считает,
пишет ответ и проверяет его моделью другого семейства. Каждый шаг виден как траектория
с моделями, токенами и задержками, а система целиком покрыта метриками, логами, трейсами
и алертами.


```mermaid
flowchart LR
    U[Web UI] --> API[FastAPI] --> Q[(Postgres: очередь Run)]
    Q --> W[Worker · LangGraph]
    W --> P[planner · qwen3.5:2b] --> S[search · qwen3.5:9b] --> A[analyst · ReAct] --> WR[writer] --> V[validator · gemma4]
    V -- revise --> WR
    V --> M[memory · L1/L2]
    W --> O[(Ollama)]
    W --> SB[sandbox]
    W -. OTLP .-> OBS[Collector → Tempo · Loki · Phoenix]
    PR[Prometheus] -. scrape .-> W
```

## Документация

| Документ | Содержание |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Модули, схема БД, граф агентов, конечные автоматы Run/NodeRun, конкурентность, память, изоляция |
| [docs/DECISIONS.md](docs/DECISIONS.md) | ADR: что выбрано и почему, трактовка неоднозначностей задания |
| [docs/C4.md](docs/C4.md) | 7 диаграмм C4 + sequence-диаграммы; PNG/SVG в `docs/diagrams/` |
| [docs/REPORT.md](docs/REPORT.md) | Отчёт-исследование по всем пунктам задания и ответы на вопросы |
| [docs/EVALS.md](docs/EVALS.md) | Методика оценки, метрики, золотой набор, LaaJ |
| [docs/OBSERVABILITY.md](docs/OBSERVABILITY.md) | Стек наблюдаемости, метрики, алерты, чек-лист скриншотов |
| [agent_workspace/](agent_workspace) | SOUL.md, AGENTS.md, TOOLS.md, MEMORY.md, GUARDRAILS.md и 9 скиллов |

## Быстрый старт

Нужен Docker с Compose v2.24+ и ~25 ГБ свободного места (образы + модели ~17 ГБ),
рекомендуется 16 ГБ RAM. Для 8 ГБ — профиль «lite» в `.env.example`.

```bash
cp .env.example .env      # необязательно: у всех переменных есть значения по умолчанию
docker compose up --build
```

При первом запуске `ollama-init` скачивает модели (`qwen3.5:2b`, `qwen3.5:9b`,
`gemma4:e4b-it-qat`, `bge-m3`). Пока он не закончит, воркер не стартует. Прогресс:
`docker compose logs -f ollama-init`. Демон `sync` при пустой базе сразу собирает
каталог с dogma.ru (около 1,5 минуты).

| Сервис | Адрес |
|---|---|
| Веб-интерфейс | http://localhost:8081 |
| API + Swagger | http://localhost:8000/docs |
| Grafana (admin / admin) | http://localhost:3000 → папка «DOGMA Agents» |
| Phoenix (траектории LLM) | http://localhost:6006 |
| Prometheus / Alertmanager | http://localhost:9090 / http://localhost:9093 |

Варианты:
- **Ollama уже установлена на компьютере** (например, Ollama для Windows с GPU):
  `docker compose -f docker-compose.yml -f docker-compose.host-ollama.yml up --build`.
- **NVIDIA GPU в контейнере + метрики GPU:** `-f docker-compose.gpu.yml`.
- **Облачная модель для роли** (например, валидатор): см. `.env.example`.
- **gVisor для песочницы** (Linux): `SANDBOX_RUNTIME=runsc`.

## Демо-сценарий

1. http://localhost:8081 → «Регистрация» (имя, email, пароль с буквами и цифрами).
2. Нажмите пример «Найди студию в ЖК Самолёт до 7 млн, от 30 квадратов». Справа
   появится траектория: контекст → планировщик → поиск → автор → валидатор → память,
   с моделью, токенами и временем каждого шага.
3. «Подбери двушку до 12 млн и посчитай ипотеку с первым взносом 20% на 20 лет»
   включит аналитика с `mortgage_calc`.
4. «Квартиры в Парке» → уточнение со списком ЖК (статус `needs_input`).
5. «Мой бюджет 9 млн, у нас двое детей», затем в новом диалоге «подбери что-нибудь под
   мой бюджет» → факты из долгосрочной памяти (вкладка «Память», там их можно удалить).
6. Поставьте 👍/👎, откройте «Трейс в Grafana» и Phoenix.
7. Алерт: `docker compose stop ollama`, отправьте запрос → через несколько минут
   `LLMErrorRateHigh` во вкладке «Алерты» и в Alertmanager.

То же через API: `POST /api/v1/auth/register` → `POST /api/v1/sessions` →
`POST /api/v1/sessions/{id}/runs` → `GET /api/v1/runs/{id}` или SSE
`GET /api/v1/runs/{id}/events`.

Оценка качества: `make eval` и `make eval-models` (отчёты в `reports/`), см. EVALS.md.

## Стек

Python 3.12 · FastAPI · LangGraph (+ AsyncPostgresSaver) · SQLAlchemy 2 async / asyncpg ·
PostgreSQL 16 + pgvector · Redis 7 · Alembic · Pydantic v2 · httpx · OpenAI SDK · Ollama ·
argon2 + JWT · OpenTelemetry · Prometheus client · React 18 + Vite + TypeScript · nginx ·
OTel Collector · Tempo · Loki · Arize Phoenix · Prometheus · Alertmanager · Grafana ·
cAdvisor · uv · ruff · mypy (strict) · pytest · vitest · ESLint.

## Разработка и тесты

```bash
# backend: нужны Postgres 16 + pgvector и Redis (TEST_DATABASE_URL / TEST_REDIS_URL)
cd backend && uv sync && uv run ruff check . && uv run mypy app && uv run pytest
cd sandbox && uv sync && uv run pytest
cd frontend && npm ci && npm run lint && npm run typecheck && npm test
make check   # всё сразу
```

Интеграционные тесты работают на настоящих Postgres и Redis: очередь с `SKIP LOCKED`,
аренды и reaper, `LISTEN/NOTIFY`, битемпоральная память на pgvector, кэш с версией
каталога, полный граф агентов с чекпойнтами (включая возобновление после «падения»
воркера посреди узла), SSE, трейсы. LLM в тестах — сценарный тестовый двойник протокола
провайдера. Итог: 313 тестов backend (покрытие ~88%), 16 тестов песочницы, 6 тестов
фронтенда. CI — `.github/workflows/ci.yml`.

## Структура

```text
backend/        FastAPI, worker, sync-демон, агенты, память, инструменты, evals, миграции, тесты
sandbox/        изолированный сервис исполнения Python-кода
frontend/       React SPA + nginx
agent_workspace SOUL/AGENTS/TOOLS/MEMORY/GUARDRAILS.md и skills/*.md
infra/          OTel Collector, Prometheus (+правила), Alertmanager, Loki, Tempo, Grafana (дашборды кодом)
docs/           архитектура, ADR, C4, отчёт, evals, наблюдаемость, диаграммы
```
