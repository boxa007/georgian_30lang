# LEGO этап 1 — модули TEXT + оркестратор-скелет (01.12.2026)

## Созданные workflow (только новые, существующие не менялись)
| Имя | id | Источник узлов | Узлов |
|---|---|---|---|
| LEGO · text.v56 | TTKMNHIu47XmmTeM | b9crSDPva1ILFdk2 (updatedAt 27.11 18:39) | 22 копии + 5 служебных |
| LEGO · text.luna6 | Bi2hWbhhkWGiml4P | oWsrehUhpezu7SMu (снимок updatedAt 01.12 10:22) | 46 копий + 5 служебных |
| LEGO · orchestrator (test) | gbg0frW7DPmlmYoq | новый | 11 |

Все три активны. Скрипт сборки: modular/build_lego1.py (повторный запуск — бэкап в backups/*_lego_pre.json и PUT по id из modular/lego_ids.json; чужие workflow не трогает — assert на имя «LEGO · »). Тест: modular/test_lego1.py.

Таблица БД dispatcher: `lego_pipelines(id, name unique, text_module_wf_id, cta_mode, image_module, image_ratio, format, publish, note, created_at)`. Строки: `lego-test-v56` → TTKMNHIu47XmmTeM, `lego-test-luna6` → Bi2hWbhhkWGiml4P (cta_mode=discussion, format=4parts, publish=none — пока не используются).

## Модуль TEXT — контракт
Вход (Execute Workflow, passthrough): `{row}` — строка Baserow как в генераторе (id, text-orig, lang [{value}] или строка, image_url, website, status…).
Выход: `{ok, story:{headline, hero_name, part1..part4, cta_part1, cta_part2, part2_label, part3_label, part4_label, final_badge, final_title, final_lead, final_quote, final_button, final_note}, meta:{module, model, duration_s, error, lang_key, check_attempt, parse_mode}}`.
Ошибка: `{ok:false, story:null, meta:{error, failed_at}}` (все выходы ошибок, что в генераторе шли в Decide Fail Status, ведут в «LEGO Fail»).

Внутри: Start → LEGO In (t0) → Edit Fields46 (row + nanobanana:'') → копии узлов: Row Source → Edit Fields4 → Edit Fields1 → Select CTA Variant1 → Limit1 → Render Story Prompt → писатель(и) … Validate Story2 → Code in JavaScript2 → Check Story ⇄ Story Fixer → Check Failed? → LEGO Out (вместо Assemble Base). Как в gen5/luna6_dry, ветка картинки/Limit между Edit Fields4 и Edit Fields1 пропущена. Restore Story (повторная публикация) не скопирован. Логика узлов не менялась; изменено только: webhookId у Wait заменён на новый (чтобы не делить с исходником), связи на Decide Fail Status/Assemble Base перенаправлены.

## Как вызывать
- Из workflow: Execute Workflow, source=database, workflowId = id модуля, вход `{row}`, ждать результата.
- Тест через оркестратор: `POST https://kuts.air2.top/webhook/lego-orch-test` с телом `{"type":"lego-test-v56","row":{...}}` → `{type, cfg, text:{ok,story,meta}, ok}`. CTA/IMAGE/LAYOUT/PUBLISH — заглушки NoOp «следующий этап». Ничего не публикует. (Это реальный запуск генерации текста — только для тестов.)

## Проверено (факты, строка 2545, lang=russian, status=DONE)
| | text.v56 | text.luna6 | luna6_dry.py (oWsr, полный текст+споры) |
|---|---|---|---|
| ok / ошибки | true / нет | true / нет | ок |
| время | 92 с | 187 с | ~3 мин |
| meta.model | gpt-5.6-luna | gpt-6-luna | — |
| 17 полей контракта, лишних нет | да | да | 15 из 17 (hero_name, cta_part1/2 уходят внутрь text/comment_text) |
| пустые поля | нет | нет | — |
| доля кириллицы в буквах | 1.0 | 1.0 | — |
| слов part1–4 | 439/471/476/815 | 385/369/461/831 | 371/475/465/576 |
| метки | ЧАСТЬ 2/3/4, ФИНАЛЬНАЯ ЧАСТЬ | то же | то же |
Типы полей совпадают с luna6_dry. GET вебхука lego-orch-test → 404 (только POST). b9cr updatedAt не изменился (27.11 18:39). Временный workflow luna6_dry удалён; в WP/FB/Baserow записей нет (в модулях нет узлов BR/WP/FB — только code/set/if/wait/limit, http только api.openai.com, openAi Story Fixer; все через Sergey_api). Модели в модулях: gpt-5.6-luna, gpt-6-sol, gpt-6-luna, gpt-6.1-terra — astra нет.

## Не проверено
- Ветки ошибок (LEGO Fail), ретрай 429 (LLM Retry Gate/Wait), фолбэк 5.6 в luna6 — не срабатывали.
- Другие языки, несколько строк, параллельные вызовы.
- Качество текста не оценивалось (сравнение только структуры).
- layout_test не гонялся: вёрстки в модуле нет, генераторы не менялись.
- Точная стоимость не снималась с биллинга.

## Важно
- oWsrehUhpezu7SMu параллельно правится (итерации v15 другим процессом: updatedAt 10:12 → 10:22 → 10:29). text.luna6 — снимок на 10:22; для обновления — перезапустить build_lego1.py.
- Затраты OpenAI (оценка по прежним замерам): text.v56 ~$0.01, text.luna6 ~$0.03, luna6_dry для сравнения ~$0.035 → итого ≈ $0.08 (лимит $1).
