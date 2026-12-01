# LEGO этап 2 — модули CTA + подключение в оркестратор (01.12.2026)

## Где лежит логика (найдено, источники только читались)
- «Да» (4parts MjMH0, updatedAt 25.11 20:23): узел `Select CTA Variant1` (категория `original`, вес 30%: 4 шага — спасибо, где продолжение, «Показать все комментарии», лайк + «Да») → промпт `Render Story Prompt` (раздел CTA_PART1/CTA_PART2: модель переписывает сид и переводит) → `Code in JavaScript2` (запасные пакеты T для ru/en/pl/uk/es + гарантия 👇). Шаблон cta_part2: «поставьте лайк и напишите «Да» 👇». В b9cr категория `original` и «Да» вырезаны (patch_copy_v2.py), поэтому text.v56/luna6 выдают нейтральный призыв.
- Споры (b9cr, 27.11 18:39 = disc_nodes.py): `Discussion Input` (промпт v9) → `Discussion AI` → `Discussion Check` → `Retry Discussion?` → `Discussion AI 2` → `Assemble Outputs2` (выбор лучшего ответа, подмена «лайк»-призыва в посте на «Продолжение — в первом комментарии 👇», 2 финальные фразы из TAILS, «ФИНАЛ» из FINAL, лимит 95 переносов).

## Созданные workflow (новые; прод не менялся)
| Имя | id | Узлов |
|---|---|---|
| LEGO · cta.da | hUxpu7FlNQ5vJlEW | 7 |
| LEGO · cta.discussion | mgddEVy2Pn4svA68 | 11 |
Оркестратор gbg0frW7DPmlmYoq обновлён (бэкап backups/gbg0frW7DPmlmYoq_*_lego2_pre.json, updatedAt 10:24:24 → 10:43:03, проверка перед PUT): заглушка CTA заменена на CTA Prep → «CTA da?» → LEGO · cta.da | «CTA discussion?» → LEGO · cta.discussion | CTA skip → CTA Collect. Ответ теста теперь `{type, cfg, text, cta, story_final, ok}`; story_final = story с cta_part1/cta_part2/part3_label из CTA.
Скрипты: modular/build_lego2.py (повтор = бэкап + PUT), modular/test_lego2.py.
lego_pipelines: добавлены `lego-test-v56-da` (text.v56, cta_mode=da) и `lego-test-luna6-disc` (text.luna6, cta_mode=discussion). Старые строки этапа 1 имеют cta_mode=discussion, поэтому теперь тоже гонят CTA.

## Контракт CTA (оба модуля)
Вход: `{story, lang, mode}` (lang — как в строке: «russian»/«ru»; mode = da | discussion; story — выход TEXT).
Выход: `{ok, mode, lang, cta_part1, cta_part2, comment_tail, part3_label, meta}`.
- cta_part1 — хвост FB-поста; cta_part2 и comment_tail — блок в конце первого комментария (перед меткой части 3); part3_label — метка части 3 («ЧАСТЬ 3» или «ЧАСТЬ 3 — ФИНАЛ» в споров).
- da: ru/en/pl/uk/es — словарь без LLM; остальные языки — перевод шаблона через OpenAI gpt-5.6-luna (проверка формата), при сбое — призыв из TEXT без «Да» (`meta.da_present=false`).
- discussion: блок gpt-5.6-luna (до 2 попыток); `meta.status` ok/soft/fallback; TAILS/FINAL только из словаря, автоперевода нет (`meta.tails_set=false` + warning для языка без записи).
- Ошибка входа: исключение (Execute Workflow с continueOnFail → оркестратор ставит `cta.ok=false`).
Отличия от генератора: «Да» всегда в варианте original (в MjMH0 он 30% — остальное нейтральное; cta_part2 с «Да» там всегда); имя героя в запасных пакетах не подставляется (ломало падеж); ключ языка не по `slice(0,2)` (у «polish»/«spanish» давало en).

## Проверено фактами (строка 2545, 3 прогона через POST /webhook/lego-orch-test)
| прогон | время | CTA |
|---|---|---|
| lego-test-v56-da, russian | 105 с | ok, 8/8 полей контракта, пустых нет, source=dict, 0 токенов, «лайк…«Да»» в cta_part1 и cta_part2, кириллица 1.0 |
| lego-test-luna6-disc, russian | 192 с | ok, status=ok, 1 попытка, 6431 токенов, блок: споры + ❤️ + 2 хвоста TAILS (👍👍👍 и 👇👇👇), part3_label «ЧАСТЬ 3 — ФИНАЛ», 69 переносов, лайк/«Да» нет |
| lego-test-v56-da, german (путь LLM) | 93 с | ok, source=llm, 768 токенов, «Ja» вместо «Да», 👇 на месте, кириллицы 0, da_present=true |
Везде text.ok=true, story_final получает cta_part1/2 из CTA. Записей наружу нет: в модулях только code/if/stickyNote/executeWorkflowTrigger и http на api.openai.com/v1/responses; нет узлов Baserow/WP/FB. Модели только gpt-5.6-luna, «astra» в JSON обоих модулей нет. MjMH0 (25.11 20:23) и b9cr (27.11 18:39) updatedAt не изменились. Оценка стоимости: ~$0.01 (v56) ×2 + ~$0.03 (luna6) + CTA ~$0.01 ≈ $0.06–0.08 (из бюджета $0.3; по биллингу не снималось).

## НЕ проверено
- Ветки ошибок CTA (нет story/lang, сбой OpenAI, fallback статус блока споров, status=soft), ветка `keep_text_cta`, повтор «Discussion AI 2».
- Подмена «лайк»-призыва в посте (post_cta_replaced) — не срабатывала; язык без TAILS/FINAL (warning) — не гонялся.
- Качество текстов CTA/споров не оценивалось; немецкий перевод только на глаз (не носитель).
- Пропуск CTA (cta_mode не da/discussion) и text_failed — не гонялись; параллельные вызовы.
- layout_test не гонялся: вёрстки в модулях нет, генераторы не менялись. FB-лимит 100 переносов — только счётчик comment_breaks (69) блока споров.
- Подключение к реальной вёрстке/публикации — этап 3.
