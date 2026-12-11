# Версии зависимостей

Все версии — единый источник истины: [`gradle.properties`](../gradle.properties).
Ниже — то, что реально разрешилось в CI на Minecraft 1.21.11 (лог сборки `build`, шаг «Gradle build»).

## Целевая среда

| Компонент | Версия | Проверено |
|---|---|---|
| Minecraft (Java Edition) | **1.21.11** (последний релиз линии 1.21.x, 9 декабря 2025) | ✅ Loom резолвит |
| Java | **21** (требование 1.21.11; 26.x требует 25) | ✅ CI `setup-java 21` |
| Fabric Loader | **0.19.5** | ✅ |
| Fabric API | **0.141.4+1.21.11** | ✅ |
| Fabric Loom | **1.17.21** (плагин `fabric-loom`) | ✅ |
| Gradle | **9.5.1** | ✅ |
| Маппинги | официальные Mojang (Loom `officialMojangMappings()`) | ✅ |

> `loom_version=1.17.21` и `gradle_version=9.5.1` — не опечатка: в 2026 году Loom ушёл в 1.17.x,
> а Loom 1.17 требует современный Gradle. Комбинация проверена сборкой, а не взята из памяти.

## Опциональные моды (compileOnly, никогда не обязательны в рантайме)

| Мод | Версия | Источник | Примечание |
|---|---|---|---|
| Sodium | `mc1.21.11-0.8.14-fabric` | `maven.modrinth:sodium` | 0.8.14 — версия, с которой совместим Iris 1.10.8 |
| Iris Shaders | `1.10.8+1.21.11-fabric` | `maven.modrinth:iris` | требует Sodium 0.8.x |
| Distant Horizons | `3.4.1-1.21.11` | `maven.modrinth:distanthorizons` | API DH входит в сам jar (отдельный `distanthorizonsapi` не подключаем — дубли классов) |
| Cloth Config | `21.11.153+fabric` | `maven.modrinth:cloth-config` | нужен upstream-коду конфигурации |
| Mod Menu | `17.0.1` | `maven.terraformersmc.com` | экран настроек |

Проверено CI-пробой Modrinth API (`api.modrinth.com/v2/project/<slug>/version?game_versions=["1.21.11"]`),
результат сохранён в `.ci/modrinth.txt`.

### Чего НЕТ под 1.21.11

| Зависимость upstream | Статус | Что делать |
|---|---|---|
| **DimLib** (`qouteall.dimlib`) — API динамических измерений | на Modrinth под 1.21.11 не публиковалась | вендорить исходник DimLib (CC0) в репозиторий и портировать его вместе с основным деревом |
| **Gravity Changer / Gravity API** | вне области задачи (не Sodium/Iris/DH) | интеграция отключена: в `qouteall/imm_ptl/core/compat/GravityChangerInterface.java` оставлена upstream-реализация по умолчанию (`invoker`, без внешних классов) |

## Что важно знать про 1.21.11

1. **1.21.11 — последний релиз старой схемы версий.** С 26.1 Mojang перешёл на `YY.D.H`, поднял требование
   до Java 25 и выпускает полностью деобфусцированные jar-файлы. Порт на 1.21.11 останется на официальных
   маппингах; переход на 26.x — отдельная работа (см. `docs/PORTING_REPORT.md`).
2. **`ResourceLocation` → `Identifier`** в официальных маппингах 1.21.11 (плюс ещё 713 переименований классов).
   Именно поэтому «просто поменять версию» не работает: сначала падает на этом.
3. **Рендер полностью другой**: `com.mojang.blaze3d.pipeline.RenderTarget`, `GpuDevice`, `CommandEncoder`,
   `RenderPass`, `RenderPipeline`, `FrameGraphBuilder`/`FramePass`. `GlStateManager` и `ShaderInstance` удалены.
