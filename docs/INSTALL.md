# Установка

> **Сначала прочитайте статус проекта.** Собранный сейчас jar — это фундамент порта: в нём нет порталов.
> Ставить его «поиграть» смысла нет; он нужен, чтобы проверить, что тулчейн 1.21.11 и слой совместимости
> собираются и загружаются. См. [`TEST_REPORT.md`](TEST_REPORT.md).

## Требования

| | |
|---|---|
| Minecraft Java Edition | 1.21.11 |
| Загрузчик | Fabric Loader 0.19.5 или новее |
| Java | 21 (обязательно для 1.21.11) |
| Fabric API | 0.141.4+1.21.11 (обязателен) |
| Sodium | опционально, рекомендуется `mc1.21.11-0.8.14-fabric` |
| Iris | опционально, `1.10.8+1.21.11-fabric` (совместим с Sodium 0.8.14) |
| Distant Horizons | опционально, `3.4.1-1.21.11` |
| Cloth Config / Mod Menu | опционально (экран настроек) |

Мод **не требует** ни Sodium, ни Iris, ни Distant Horizons: все три подключены как опциональные,
их отсутствие не мешает запуску (`fabric.mod.json` объявляет их в `suggests`, а не в `depends`).

## Куда положить jar

1. Установите Fabric Loader для 1.21.11 (инсталлятор Fabric).
2. Положите в `.minecraft/mods/`:
   * `fabric-api-0.141.4+1.21.11.jar` (обязательно);
   * `immersive-portals-compact-<версия>.jar` (этот мод);
   * по желанию — Sodium / Iris / Distant Horizons / Cloth Config / Mod Menu.
3. Запустите профиль Fabric 1.21.11.

## Где взять jar

Сборка идёт в GitHub Actions (`.github/workflows/build.yml`) на каждый push:

* откройте вкладку **Actions → build → последний запуск**;
* внизу раздела **Artifacts** скачайте `immersive-portals-compact-<sha>`;
* внутри zip — `build/libs/immersive-portals-compact-<версия>.jar` (и `-sources.jar`).

Локальная сборка:

```bash
# JDK 21 в PATH, Gradle 9.5.1 (или ./gradlew после `gradle wrapper`)
gradle build
ls build/libs/
```

`gradle runClient` поднимает дев-клиент; чтобы в нём были Sodium и Iris, добавьте их как `modLocalRuntime`
(по умолчанию они подключены только как `modCompileOnly`, чтобы сборка не тянула моды в прод).

## Диагностика

* В `logs/latest.log` этот мод пишет строки с префиксом `ImmersivePortals-Compact`:
  * `Optional graphics mods: sodium=… iris=… distantHorizons=…` — детект опциональных модов;
  * `Render state reset after world unload (…)` — сработал guard при выходе из мира (debug-уровень);
  * `Main render target has closed attachments after … ; rebuilding` — сработала починка render target
    (признак того самого бага с пропадающим GUI).
* Если игра не стартует, проверьте: версию Java (должна быть 21), наличие Fabric API, отсутствие
  конфликтующих версий Sodium/Iris (Iris 1.10.7 требует Sodium 0.8.12, Iris 1.10.8 — 0.8.14).
