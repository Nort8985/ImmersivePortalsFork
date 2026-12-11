# Отчёт о внесённых изменениях

Цель: портировать Immersive Portals (upstream: ветка `1.21`, Minecraft 1.21.1, v6.0.6, Apache-2.0)
на Minecraft 1.21.11 Fabric, с опциональной совместимостью Sodium / Iris / Distant Horizons.

Документ описывает **что реально сделано**, **как это проверено** и **что осталось**.
Всё, что не проверено запуском игры, названо непроверенным — см. [`TEST_REPORT.md`](TEST_REPORT.md).

---

## 0. Исходные данные

| | |
|---|---|
| Upstream | `iPortalTeam/ImmersivePortalsMod`, ветка `1.21` (архивирован в апреле 2026) |
| Импортировано | 490 java-файлов, 69 422 строки, 181 миксин-класс |
| Клиентский рендер | `qouteall/imm_ptl/core/render` — 19 файлов, 6 348 строк |
| Совместимость | `qouteall/imm_ptl/core/compat` — 36 файлов (Sodium, Iris, …) |
| Целевая версия | 1.21.11, официальные маппинги Mojang, Java 21 |

---

## 1. Методология: как портировать 10 версий разницы без компилятора

В песочнице нет JDK, нет доступа к `maven.fabricmc.net` / `libraries.minecraft.net` / Modrinth и нет GPU,
поэтому локальная сборка невозможна. Вместо этого использован **GitHub Actions как единственный компилятор**
(workflow `build`), а API 1.21.11 получен из первоисточника:

1. **Дамп маппингов** (шаг CI «Dump mappings»): официальные маппинги Mojang для 1.21.1 и 1.21.11
   (`piston-meta.mojang.com`, `client_mappings`) + Fabric intermediary для обеих версий
   (`maven.fabricmc.net`) → `.ci/mappings/*.gz`.
2. **Карта переименований** (`tools/mapdiff.py`): версии склеиваются через intermediary —
   `official(1.21.1) ←obf→ intermediary ←obf→ official(1.21.11)`. Члены сопоставляются по паре
   (обфусцированное имя, дескриптор), иначе короткие обфусцированные имена (`a`, `b`) дают мусор
   (первая версия инструмента именно этим и «прославилась»: 10 953 ложных переименования члена).
   Результат: **714 переименований классов**, 1 562 переименования членов, 0 конфликтов.
3. **Кодмод импорта** (`tools/import_upstream.py`): копирует дерево `qouteall/**` и переименовывает
   классы в импортах, полных ссылках и простых именах (только в файлах, которые этот класс импортируют),
   не трогая строки и комментарии.
4. **Проверка API** (`tools/api.py`): любой класс/член 1.21.11 можно проверить по дампу —
   `python3 tools/api.py members net.minecraft.client.Minecraft | grep -i camera`.
   Все утверждения в этом отчёте о сигнатурах 1.21.11 получены этим инструментом, а не по памяти.
5. **Статический чекер импортов** (`tools/check_imports.py`) находит классы, которых в 1.21.11 нет.
6. **Дайджест CI**: логи `gradle build` и `gradle compileJava -PportFull` урезаются до ошибок и
   коммитятся в `.ci/errors.txt` / `.ci/ported-errors.txt` (прямое скачивание логов Actions из песочницы
   заблокировано, поэтому канал собственный).

---

## 2. Что изменено в проекте

### 2.1 Система сборки (новое)

* `settings.gradle`, `build.gradle` — Fabric Loom 1.17.21, Gradle 9.5.1, Java 21, официальные маппинги.
* `gradle.properties` — единственный источник версий (см. [`VERSIONS.md`](VERSIONS.md)).
* Опциональные моды подключены как `modCompileOnly`: мод **запускается без них**, классы Sodium/Iris/DH
  в основной код не линкуются, кроме изолированных точек.
* `src/ported/java` подключается как source dir **только** при `-PportFull`. Причина: импортированное дерево
  ещё не компилируется, а `jar` должен оставаться собираемым артефактом.

### 2.2 Fabric-метаданные

* `fabric.mod.json`: id `imm_ptl_compact`, entrypoint `main`, client entrypoint, `suggests` для
  `sodium` / `iris` / `distanthorizons` (не `depends` — иначе мод не запустится без них).
* `imm_ptl_compact.accesswidener`: доступ к приватным членам, которые IP использует штатно
  (`ServerPlayer.server`, `Minecraft.cameraEntity`, `Level.isClientSide`, `ClientChunkCache.level`,
  `ChunkMap$TrackedEntity`). Дескрипторы выверены по дампу 1.21.11 — первая версия AW вообще не
  загружалась (`ClassTweakerFormatException`), потому что формат требует дескриптор поля.

### 2.3 Слой совместимости (новое, компилируется)

* `compat/ModCompat` — детект Sodium / Iris / Distant Horizons через `FabricLoader`, с кэшем и
  `catch (Throwable)`, чтобы сломанное состояние загрузчика не валило игру.
* `compat/IrisApiQuery` — обращение к Iris API (наличие шейдерпака) в отдельном классе через рефлексию:
  если Iris нет или API изменился → «шейдеры выключены» вместо краша/NoClassDefFoundError.
* `mixin/ModMixinGate` (`IMixinConfigPlugin`) — **условная регистрация миксинов**: миксины в пакетах
  `…mixin.sodium`, `…mixin.iris`, `…mixin.distanthorizons` применяются только при наличии соответствующего
  мода. Это требование задачи «сделай совместимость необязательной» реализовано инфраструктурно.

### 2.4 Защита состояния рендера (новое, компилируется)

`client/RenderStateGuard` — адресует описанный баг «после повторного входа в мир исчезает GUI»
(чат, инвентарь, пауза, главное меню):

* учёт вложенных рендеров мира (`beginNestedWorld`/`endNestedWorld`) с backup/restore проекционной
  матрицы (`RenderSystem.backupProjectionMatrix()` / `restoreProjectionMatrix()` — существуют в 1.21.11);
* учёт открытых `RenderPass` и их принудительное закрытие при выходе из мира (незакрытый pass —
  классическая причина «залипшего» состояния);
* уничтожение off-screen `RenderTarget`-ов порталов между мирами (закрытие `GpuTexture`);
* восстановление главного render target: если его color/depth текстуры закрыты
  (сигнатура «чёрного экрана» и пропавшего GUI) — вызывается `RenderTarget.resize(w, h)`, чтобы
  пересоздать вложения;
* всё в `try/catch` — guard не имеет права уронить клиент сам.

Подключение: `client/ImmersivePortalsClient` вешает `resetAfterWorldUnload` на
`ClientPlayConnectionEvents.DISCONNECT` и `JOIN`.

**Важно:** это реализация профилактики/восстановления, а не подтверждённое исправление — в игре она
не проверялась (см. `TEST_REPORT.md`).

### 2.5 Миграция импортированного дерева

Выполнено механически:

* 714 переименований MC-классов (например `net.minecraft.resources.ResourceLocation` → `Identifier`);
* 63 замены простых имён в 31 файле по белому списку (`tools/apply_simple_renames.py`):
  `ResourceLocation→Identifier`, `DimensionTransition→TeleportTransition`, `BakedModel→BlockStateModel`,
  `WeightedRandomList→WeightedList`, `RelativeMovement→Relative`.
  Белый список намеренно узкий: `Random→RandomPoolAlias` и `ShaderInstance→GlProgram` из таблицы
  переименований **не применяются** — текстуальная замена молча изменила бы поведение;
* `Ticket<T>` / `TicketType<T>` → без generic-параметра (в 1.21.11 они не параметризованы) — 5 файлов;
* интеграция Gravity Changer вырезана из `GravityChangerInterface` (вне области задачи; upstream-fallback
  без внешних классов сохранён).

### 2.6 Динамика компиляции импортированного дерева

| Раунд | Что сделано | Ошибок javac |
|---|---|---|
| импорт + переименования классов | — | **2 488** |
| r1 | корректный access widener, Ticket-дженерики, Gravity Changer, версии зависимостей | **2 178** |
| r2 | белый список простых имён | **2 080** |

Это честная цифра: дерево **не компилируется**, и до «0» остаётся большая работа (раздел 4).

---

## 3. Остаток работ: разбивка по подсистемам

Срез на последнем прогоне CI (`.ci/ported-errors.txt`):

| Кол-во | Категория | Комментарий / план |
|---|---|---|
| 1 464 | `cannot find symbol` | сводная категория; внутри — рендер, DimLib, NBT, chunk-система |
| 122 | `MyRenderHelper` | raw GL → новая абстракция (см. раздел 4) |
| 166 | Optional-геттеры NBT (`getInt/getCompound/getList` → `Optional`) | механизируемо: `getIntOr(k, default)`, `getCompoundOrEmpty(k)`, `getListOrEmpty(k)`; ~150 мест |
| 76 | `Portal` (сущность) | сериализация `ValueInput/ValueOutput`, `hurtServer`, `EntityType.create(EntitySpawnReason)` |
| 108 | Iris-рендерер (`IrisPortalRenderer`, `ExperimentalIrisPortalRenderer`, `IPIrisHelper`) | требует Sodium/Iris API 1.10.8 + новый render pipeline |
| ~96 | команды (`PortalCommand`, `PortalDebugCommands`) | `hasPermission(int)` удалён: `Commands.hasPermission(PermissionSet)` |
| 66 + 12 | `AlternateDimensions`, DimLib (12 импортов) | нужен вендоринг DimLib |
| ~90 | chunk-система (`ChunkMap.TrackedEntity`, `Ticket`, `DistanceManager`) | часть лечится AW, часть — переписыванием трекинга |
| ~80 | GUI/`GuiGraphics` | поза стала `Matrix3x2f` (`pushMatrix`/`popMatrix`), `int` больше не подходит |
| 148 | обращения к удалённому GL API (`GlStateManager`, `ShaderInstance`, `VertexBuffer`, `Program`) | только переписывание |
| ~40 | Fabric API: `FabricBlockSettings`, `FabricEntityTypeBuilder`, `BlockRenderLayerMap` (v1) | замены на актуальные API 0.141.x |

### 4. Рендер: почему это «стена» и как её брать

В 1.21.11 нет `GlStateManager`, `ShaderInstance`, `VertexBuffer`, `Program`, `RenderSystem.depthMask/colorMask`,
старого `Framebuffer`. Есть:

```
com.mojang.blaze3d.systems.{GpuDevice, CommandEncoder, RenderPass, RenderSystem}
com.mojang.blaze3d.pipeline.{RenderPipeline, RenderTarget, BlendFunction}
com.mojang.blaze3d.textures.{GpuTexture, GpuTextureView, GpuSampler, TextureFormat}
net.minecraft.client.render.{FrameGraphBuilder, FramePass, OutputTarget, WorldRenderer}
```

Immersive Portals по своей природе делает то, чего новый рендерер не предполагает: **рисует другой мир
в середине кадра**, с собственной проекцией, собственным framebuffer и клиппингом по форме портала.
Предлагаемая архитектура (её и надо реализовывать):

1. **`PortalRenderTarget`** — обёртка над `RenderTarget` + `GpuTextureView`, создаётся через
   `RenderSystem.getDevice().createTexture(...)`, регистрируется в `RenderStateGuard.trackTarget`.
2. **`PortalRenderPass`** — `CommandEncoder.createRenderPass(supplier, colorView, OptionalInt,
   depthView, OptionalDouble)`, рисуем вторым «миром», закрываем в `finally`, `trackPass/releasePass`.
3. **Клиппинг по порталу** — вместо `glStencilFunc` (удалён) используется либо stencil-вложение нового
   `RenderPass` (если станет доступно в API), либо попиксельный `discard` в шейдере портальной геометрии
   через `RenderPipeline` с кастомным фрагментным шейдером.
4. **Встраивание в кадр** — `FramePass`/`FrameGraphBuilder`: портальный проход должен стать зависимостью
   основного прохода мира (`dependsOn`/`transfer`), иначе получим тот самый «чёрный экран».
5. **Sodium 0.8** — интеграция через `net.caffeinemc.mods.sodium` (имя пакета сменилось!):
   нужно отдельно проверить `ChunkTrackerHolder`, `LevelRendererExtension`, `SpriteUtil`.
6. **Iris 1.10.8** — шейдерпак-рендер выполняется для «основного» мира; для мира за порталом нужно
   корректно наследовать `RenderPipeline`/uniform-состояние; исследование API — обязательный шаг.
7. **Distant Horizons 3.4.1** — LOD-рендер вызывается на уровне `WorldRenderer`; для портального мира
   нужно вызвать DH-рендер с чужой `ClientLevel`/камерой, что требует DH API `IDhApiRenderProxy`.

Пока этого нет, любые заявления «порталы работают с Sodium/Iris/DH» были бы ложью.

### 5. Приоритетный план продолжения

1. **DimLib** — вендорить исходник (CC0) и портировать (12 импортов, ~150 ошибок). Без него не живут
   динамические измерения и DimStack.
2. **NBT Optional API** (~150 ошибок) — механический кодмод с белым списком геттеров.
3. **Chunk/entity tracking** — AW + переписывание `ImmPtlChunkTickets`, `IEDistanceManager`, `MixinChunkMap_E`.
4. **Команды/GUI** (`Matrix3x2f`, `PermissionSet`).
5. **Рендер** — по архитектуре из раздела 4; начать с `PortalRenderTarget` + один портал в одном
   измерении, затем межмировые, затем клиппинг, затем Sodium, затем Iris, затем DH.
6. **Тесты** — только после этого имеет смысл матрица из 5 конфигураций; в песочнице она невозможна.

---

## 6. Как читать логи CI

Каждый push запускает `.github/workflows/build.yml`. Результаты коммитятся в `.ci/`:

| Файл | Что внутри |
|---|---|
| `.ci/errors.txt` | итог сборки jar: exit code, ошибки javac, «What went wrong» |
| `.ci/ported-errors.txt` | компиляция импортированного дерева: число ошибок, 400 первых с контекстом, гистограмма, топ файлов |
| `.ci/mappings/*.gz` | дампы официальных маппингов и intermediary для 1.21.1 и 1.21.11 |
| `.ci/modrinth.txt` | версии Sodium/Iris/DH/Cloth/ModMenu под 1.21.11 |
| `.ci/rename.json` | карта переименований классов/членов 1.21.1 → 1.21.11 |

Локально: `git pull` и смотреть `.ci/`. Пересобрать карту: `python3 tools/mapdiff.py --old-mojmap … `
(параметры — в шапке файла).
