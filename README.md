# Immersive Portals – Sodium/Iris/DH Compact Fork (Fabric 1.21.11)

Порт [Immersive Portals](https://github.com/iPortalTeam/ImmersivePortalsMod) на **Minecraft 1.21.11 / Fabric**
с подготовленной совместимостью с **Sodium**, **Iris Shaders** и **Distant Horizons**.

> ## ⚠️ Честный статус: это фундамент, а не готовый играбельный порт
>
> На момент этого коммита в репозитории **нет работающих порталов**. Собрано и проверено CI:
> 1. тулчейн 1.21.11 (Loom 1.17.21 / Gradle 9.5.1 / JDK 21 / Fabric API 0.141.4+1.21.11) — разрешается и собирает `.jar`;
> 2. импортирован весь исходник Immersive Portals (490 файлов, 69 422 строки) и применена механическая миграция маппингов 1.21.1 → 1.21.11;
> 3. написан и **компилируется** слой совместимости (детект Sodium/Iris/DH, условная регистрация миксинов) и защита состояния рендера (лечение пропадающего GUI).
>
> Не сделано: порт клиентского рендера порталов. В 1.21.9–1.21.11 Mojang заменил raw-OpenGL Blaze3D на
> `GpuDevice` / `RenderPass` / `RenderPipeline` / `FramePass`: классы `GlStateManager`, `ShaderInstance`,
> `VertexBuffer`, `RenderSystem.depthMask/colorMask`, `Program`, старый `Framebuffer` **удалены**.
> Клиентский рендер IP (19 файлов, 6 348 строк, 148 обращений к удалённому API + 181 миксин) требует
> переписывания, а не переименования. Подробности, цифры и план — в
> [`docs/PORTING_REPORT.md`](docs/PORTING_REPORT.md).

## Что проверено, а что нет

| Проверка | Статус | Чем подтверждено |
|---|---|---|
| Резолв MC 1.21.11 + Loom 1.17.21 + Fabric API 0.141.4+1.21.11 | ✅ | лог CI, `gradle build` exit 0 |
| Резолв Sodium 0.8.14 / Iris 1.10.8 / DH 3.4.1 (compileOnly) | ✅ | лог CI |
| Сборка `.jar` | ✅ | артефакт CI `immersive-portals-compact-<sha>` |
| Компиляция слоя совместимости и render-guard | ✅ | `gradle build` exit 0 |
| **Загрузка мода в реальном Fabric-сервере 1.21.11** (entrypoint, mixin-конфиг, access widener, создание мира) | ✅ | `.ci/server-smoke.txt`: `Immersive Portals Compact (Fabric 1.21.11) common init`, `Done (4.2s)!` |
| Механическая миграция маппингов (714 классов, 63 простых имени) | ✅ | `tools/mapdiff.py` + `tools/apply_simple_renames.py` |
| Компиляция импортированного дерева (`-PportFull`) | ❌ 2 080 ошибок из 2 488 исходных | `.ci/ported-errors.txt` |
| **Запуск клиента игры в 5 конфигурациях** | ❌ **не проводился** | в песочнице нет GPU и клиента игры; проверен только выделенный сервер |
| Работа порталов, Sodium, Iris, DH, GUI | ❌ не проверялось в рантайме | см. `docs/TEST_REPORT.md` |

## Сборка

```bash
# нужен JDK 21
./gradlw build            # (после `gradle wrapper`) → build/libs/immersive-portals-compact-*.jar
gradle build              # либо напрямую установленным Gradle 9.5.1
gradle build -PportFull   # компиляция импортированного дерева IP (сейчас падает, см. отчёт)
gradle runClient          # дев-клиент с Sodium + Iris (dev_runtime)
```

Всё, что нужно для сборки, уже проверено в GitHub Actions — workflow
[`.github/workflows/build.yml`](.github/workflows/build.yml) собирает jar на каждый push и выкладывает его
артефактом. Логи сборки публикуются в каталог `.ci/` (см. `docs/PORTING_REPORT.md`, раздел «Как читать логи CI»).

## Документация

| Документ | Содержание |
|---|---|
| [`docs/INSTALL.md`](docs/INSTALL.md) | установка jar и модпака, требования |
| [`docs/VERSIONS.md`](docs/VERSIONS.md) | таблица версий зависимостей и откуда они взяты |
| [`docs/PORTING_REPORT.md`](docs/PORTING_REPORT.md) | отчёт о внесённых изменениях, методология, остаток работ |
| [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md) | реально проведённые тесты и известные ограничения |
| [`docs/COMPAT.md`](docs/COMPAT.md) | устройство совместимости с Sodium / Iris / DH, почему это сложно |
| [`NOTICE.md`](NOTICE.md) | авторство и лицензии (upstream — Apache-2.0) |

## Структура репозитория

```
src/main/java/com/nort8985/imm_ptl_port/   код этого форка (точка входа, compat, render-guard)
src/ported/java/qouteall/                  импортированный upstream IP (пока за флагом -PportFull)
src/main/resources/                        fabric.mod.json, mixin-конфиг, access widener
tools/                                     mapdiff.py, api.py, import_upstream.py, check_imports.py
.ci/                                       дайджесты сборки CI (mapping-дампы, логи, счётчики ошибок)
```

Лицензия: Apache-2.0, как у upstream. См. [`LICENSE`](LICENSE) и [`NOTICE.md`](NOTICE.md).
