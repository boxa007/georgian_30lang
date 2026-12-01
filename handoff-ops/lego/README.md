# LEGO · стандартные модули (std)

Принцип: только стандартные ноды n8n (Set, IF, Switch, Wait, OpenAI, Execute Workflow, Postgres, Webhook).
Code — только там, где стандартной ноды нет; у каждого такого узла первая строка «JS-ИСКЛЮЧЕНИЕ: причина». HTTP-нод в модулях нет.
Старые модули («LEGO · …» без [std]) и вся прод-связка не тронуты.

| Модуль | workflow id | было Code+HTTP | стало Code / HTTP | Проверено |
|---|---|---|---|---|
| cta.da [std] | ELbH8kWk24CS6S6E | 3+1 | 0 / 0 | ru (словарь), de и fr (LLM) — ok |
| cta.discussion [std] | NXOqiNRiP77BTH1z | 6+2 | 2 (Judge, Fit breaks) / 0 | pt, строка 2545: ok, подмена «лайк»-призыва и сжатие переносов — ok |
| text.v56 [std] | hoSJRUcSr5F1TBvk | 15+2 | 1 (Check Story) / 0 | 2545: ok, 17 полей, 95–123 с |
| text.luna6 [std] (из живой v20f) | 5dOvUkfzzD3mSOkR | 28+9 | 8 / 0 | см. отчёт |
| layout [std] | oYfcY9kK92NdGxOz | Assemble Base + Interlink + Backlink | 1 (Fit) / 0 | байт-в-байт с боевым Assemble Base/Build Interlink на 3 наборах (pt, длинный текст с жатием переносов, georgian) |
| image [std] | PvoCzJjWUY2e4ccv | 0 | 0 / 0 | маршрутизация и валидация (none/remake/textimg/ошибочный режим); ЖИВАЯ генерация не гонялась |
| publish [std] | DTk6Kl20d4gqW0do | 0 | 4 HTTP (WP×3, Baserow×3 — см. ниже) / по умолчанию dry_run | dry-run проверен: запросы совпадают с боевыми по составу полей, ссылки interlink/backlink встают; ЖИВАЯ запись не гонялась |
| orchestrator [std] | 0bkTqzB3bekQCv7V | 5+0 | 0 / 0 | сквозной std-v56-da, строка 2544 (es): текст → «Да» → IMAGE(пропуск) → LAYOUT, ok, 96 с |

## Почему остались Code
- Check Story — регулярки по 7 полям + пересечение предложений между частями.
- Judge (споры) — ~14 критериев и словарь «комментарии» на 33 языках.
- Fit breaks — цикл склейки строк под лимит 100 переносов FB.
- text.luna6: Two Drafts, Choose Draft, Draft B, Choose Final (разбор/выбор черновиков, подсчёт ошибок фактов), Seam Lint (чистка швов), Shape Fallback, Plan Split Fallback (алфавиты).
  Это код живой v20f без изменений логики; модуль пересобирается скриптом `build_luna6_std.py` из актуальной `oWsrehUhpezu7SMu`.

## Что заменено на стандартное
- HTTP→OpenAI-нода (json_schema, reasoning). Ответ OpenAI-ноды уже объект — тонкий Set «Norm …» возвращает text в строку, чтобы код v20f не менять.
- Повтор при 429: IF + Wait (экспонента 15…240 с) вместо Rate Probe/Compute Backoff.
- Парсинг, длины, правки (Build/Apply Fix), вход/выход/ошибки, словарь «Да», выбор языка (Switch), конфиг из БД (Postgres с параметром) — Set/IF/Switch.

## Файлы
`*.json` — выгрузки, `build_*.py` — сборка (повтор = бэкап в ../backups и PUT), `lib.py`, `src/` — исходные старые модули и снимок живой v20f.
Тест-обвязки (вызывают только свои [std]-модули, ничего не публикуют): `/webhook/lego-std-test-cta-da|-text|-disc|-luna6|-layout|-image|-publish(dry)`; оркестратор: `/webhook/lego-std-orch {type,row}` (типы std-v56-da, std-luna6-disc в lego_pipelines).
Нода OpenAI: поле reasoning задаётся как `options.reasoning.reasoningOptions.effort`.

## IMAGE и LAYOUT
- layout: вёрстка FB-поста, первого комментария, WP-страниц, блока перехода и «назад»; тест вёрстки внутри (meta.layout_issues) + `layout_test_std.py` (ИТОГ: ВСЁ ЧИСТО). Единственный Code — Fit (лимит переносов).
- image: единый вход {mode remake|textimg|none, ratio 1:1|4:5, ...} поверх боевых подworkflow (bQby/JtLf/rpZ9/qfjz, не менялись; Replicate там HTTP по необходимости).

## PUBLISH
- Порядок как в боевом: сохранить тексты (wpready) → часть 4 в WP → LAYOUT B (блок перехода) → страница 1–3 → LAYOUT C (блок «назад») → обновить часть 4 → Baserow DONE. Ошибки: до WP — `wpready` (повтор), после — `FAILED` (дубли не плодим).
- **По умолчанию `dry_run=true`**: наружу ничего не пишется, возвращается `planned` (все тела запросов). Живая запись — только `dry_run:false` явно.
- HTTP остаётся и вот почему: WordPress — сайт и токен лежат в данных строки (сайтов много), у стандартной WP-ноды учётка фиксирована на один сайт; Baserow — наш Baserow открывается только токеном базы (REST), а единственная учётка Baserow-ноды ('Baserow account') входит в другую рабочую область (ERROR_USER_NOT_IN_GROUP). Когда появится baserowApi-учётка нашего Baserow, три узла `BR …` заменяются на Baserow-ноду.
- Facebook этим генератором не публикуется (его постит отдельный поток из полей fb-text/comment-text), поэтому в PUBLISH его нет.

## Не сделано
Живая проверка PUBLISH (нужны тестовый сайт и тестовая таблица); ветки ошибок (Fail), 429-повтор, второй черновик luna6 и Story Fixer не срабатывали в тестах.

## Диспетчер LEGO (новый, независимый от прода)
Отдельные таблицы (`lego_jobs`, `lego_claims`, `lego_tick_log`) и реестр `lego_pipelines` (правила как данные, как в `pipelines`), свои вебхуки — прод-диспетчер (`dispatch-v2`, тик v3) не затронут и не знает о нём.
| Workflow | id | Назначение |
|---|---|---|
| LEGO · dispatcher API [std] | rDI2t9xi3rPJbBC6 | GET `/webhook/lego-dispatch`: старт, `dry=1` (план без захвата), `status=1`, `stop=1`, `resume=1` |
| LEGO · dispatcher tick [std] | ahy0jrgeTwPgrbb9 | каждые 15 с запускает проход по каждой задаче; **НЕ активен** до живого теста |
| LEGO · dispatcher pass [std] | jd0d2ZpPM4DmLMv7 | проход: читает Baserow + сайты, Plan, захват, запуск воркеров |
| LEGO · worker [std] | EXQzjSCVctAmS8ZU | строка → TEXT → CTA → (IMAGE в live) → PUBLISH |

Запуск: `/webhook/lego-dispatch?type=lego-v56-da&tableId=123&limit=5&parallel=2&dry=1` (сухой), без `dry` — задача, `publish=dry|live` (по умолчанию dry: воркер ничего не публикует и возвращает строке прежний статус).
Типы: `lego-v56-da`, `lego-luna6-disc` (правила скопированы с 4parts-remake-luna6; новый тип = строка в lego_pipelines).

### Надёжность и скорость (что заложено)
- Захват строки атомарный: уникальный индекс открытых claims + вставка до записи в Baserow; два прохода не возьмут одну строку.
- Воркер запускается асинхронно (Execute Workflow без ожидания): проход не держится за долгую генерацию, замок 90 с снимается сразу после захвата.
- Справедливое деление: общий потолок 12 одновременных строк делится поровну между запущенными задачами (разные таблицы и наборы не мешают друг другу), `parallel` задачи — верхняя граница.
- Предохранитель: 8+ сбоев (retry/timeout/worker-failed) за 15 мин без единого успеха → задача на паузу + алерт в Telegram, `resume=1` возобновляет.
- Из Plan боевого диспетчера: освобождение зависших, исчерпание повторов (3 за 24 ч → FAILED), RETRY сразу освобождает слот, чтение занятых строк вне окна 200 строк.
- Сбой запуска воркера возвращает строку в прежний статус; сбой до WP → статус пустой + RETRY (повтор без дублей), после WP → FAILED.
- Одна задача на пару «тип + таблица» (уникальный индекс), защита от двойного старта (409).

### Проверено
Сухой план на реальной таблице 123 (ready=1, сайт найден), старт/дубль/неизвестный тип/статус/стоп, воркер на реальной строке 12 (dry, запись ушла в несуществующую таблицу).
### НЕ проверено (нужны тестовый сайт + таблица)
Живой захват (PATCH Processing), запуск воркера из прохода, тик, предохранитель, возврат статусов, publish=live.

## Контроль версий (откат любой части)
`python3 vc.py …` (папка `versions/`, коммитится в git; каждая сборка через `deploy()` делает снимок автоматически — до и после).
- `vc.py snap -m "текст"` — снимок всех частей (только изменившихся) и реестра `lego_pipelines`
- `vc.py list [часть]` — версии; `vc.py diff часть [A [B]]` — что поменялось (узлы, связи)
- `vc.py rollback часть N` — откат ОДНОЙ части на версию N (перед откатом текущее состояние само снимается как версия; активность workflow сохраняется; результат сверяется)
- `vc.py tag МЕТКА` / `vc.py rollback-tag МЕТКА` — релиз всего набора и откат всех частей на него (метка `baseline-1` — состояние на 01.12 вечером)
- `vc.py registry [N]` — показать версии реестра / вернуть правила типов на версию N
Части: cta.da, cta.discussion, text.v56, text.luna6, layout, image, publish, worker, orchestrator, dispatcher_pass|tick|api. Проверено: изменение → версия → откат → состояние совпало, workflow остался активным.
