# Авторство и лицензии

## Этот проект

Immersive Portals – Sodium/Iris/DH Compact Fork (Fabric 1.21.11).
Форк, поддерживаемый **com.nort8985**. Лицензия: **Apache-2.0** (см. [`LICENSE`](LICENSE)).

## Upstream

* **Immersive Portals** — qouteall и участники проекта,
  <https://github.com/iPortalTeam/ImmersivePortalsMod>, ветка `1.21` (Minecraft 1.21.1, v6.0.6),
  лицензия **Apache-2.0**.
  Исходный код импортирован в `src/ported/java/qouteall/**` и модифицируется в рамках этого форка.
  Пакеты `qouteall.*` сохранены намеренно — чтобы diff с upstream оставался читаемым.

## Использованные внешние материалы

| Материал | Использование | Лицензия |
|---|---|---|
| Официальные маппинги Minecraft (Mojang) | миграция API 1.21.1 → 1.21.11 (в `.ci/mappings`, не входит в jar) | распространяются Mojang «as-is», не перераспространяются в изменённом виде |
| Fabric intermediary | сопоставление версий в `tools/mapdiff.py` | Apache-2.0 (FabricMC) |
| Fabric API, Fabric Loader, Loom | сборка и рантайм | Apache-2.0 |
| Sodium, Iris, Distant Horizons | опциональные зависимости (compileOnly), в jar не входят | их собственные лицензии |

## Что НЕ входит в репозиторий

Код Minecraft (Mojang), коды Sodium/Iris/DH, шейдерпаки. Всё это подключается как зависимости при сборке.
