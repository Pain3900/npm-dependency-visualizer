# Конфигурационное управление. Вариант №15

CLI для анализа зависимостей пакетов npm. Для запуска нужен Python 3.10+.
Сборка и установка Python-библиотек не требуются.

```sh
./run.sh --package is-odd --repo https://registry.npmjs.org
python3 -m unittest discover -v
```

| Опция | Назначение |
| --- | --- |
| `--package` | Имя npm-пакета, в том числе `@scope/name`, или имя локальной вершины |
| `--repo` | URL реестра npm или путь к локальному JSON |
| `--test` | Читать тестовый репозиторий из JSON |
| `--ascii` | Печатать ASCII-дерево |
| `--filter TEXT` | Исключать имена, содержащие заданную подстроку |

На первом этапе CLI печатает параметры в формате `ключ=значение`.
Флаги `--test` и `--ascii` задаются без значения.

На втором этапе приложение запрашивает JSON по адресу
`<реестр>/<имя>/latest` и печатает `имя диапазон` для каждой записи
в поле `dependencies`. Для scoped-имени разделитель `/` кодируется
как `%2F`. Для запроса используется `urllib.request`.

Эти режимы доступны в первых двух коммитах истории.

## Тестовый репозиторий

Файл JSON описывает списки прямых зависимостей. Имена состоят из
заглавных латинских букв. Каждый зависимый пакет тоже должен быть ключом
объекта, а пакет без зависимостей задаётся пустым списком.

```sh
./run.sh --package A --repo tests/repository.json --test
./run.sh --package A --repo tests/repository.json --test --filter D
./run.sh --package E --repo tests/repository.json --test
./run.sh --package I --repo tests/repository.json --test
```

Команды показывают общую зависимость, удаление вершины фильтром, цикл
из трёх вершин и петлю. Итеративный DFS хранит путь в стеке. Ребро к
вершине из текущего пути образует цикл. Уже обработанная вершина может
встречаться в списках нескольких пакетов. Фильтр исключает зависимость
и обход через неё. Если фильтр совпадает с именем корня, CLI выдаёт ошибку.

## Порядок загрузки

Флаг `--order` печатает вершины по завершению обхода DFS. Для каждого
ребра зависимость появляется раньше пакета, которому она нужна. При
цикле такой порядок невозможен, поэтому CLI выводит цикл и завершает
работу с кодом 1.

```sh
./run.sh --package A --repo tests/repository.json --test --order
# D -> B -> C -> A
./run.sh --package A --repo tests/repository.json --test --filter D --order
# B -> C -> A
./run.sh --package H --repo tests/repository.json --test --order
# H
./run.sh --package E --repo tests/repository.json --test --order
# Порядок загрузки невозможен: цикл E -> F -> G -> E
```

Для `is-odd` порядок по зависимостям будет `is-number -> is-odd`.
Штатная команда `npm ls --all` показывает установленное дерево от
родителя к зависимостям. По этому дереву можно сверить отношение
предшествования. Последовательность строк в нём отражает структуру
графа, а порядок планирования загрузки npm может включать параллельные
запросы и использование кэша.

## Визуализация

По умолчанию CLI печатает исходник Mermaid, сохраняет его как
`graph.mmd`, создаёт `graph.svg` и открывает SVG в браузере.
Файлы создаются в текущей папке и обновляются при повторном запуске.

| Опция | Назначение |
| --- | --- |
| `--order` | Вывести порядок загрузки вместо визуализации |
| `--ascii` | Напечатать дерево и сохранить оба файла без запуска браузера |
| `--no-open` | Сохранить оба файла и напечатать Mermaid без запуска браузера |

Пометка `(see above)` указывает на уже раскрытую вершину. Циклы
печатаются в stderr. В SVG и Mermaid сохраняются все рёбра, в том числе
повторные входы в общую вершину и рёбра циклов.

Три команды для проверки без сети:

```sh
./run.sh --package A --repo tests/repository.json --test --ascii
./run.sh --package E --repo tests/repository.json --test --ascii
./run.sh --package H --repo tests/repository.json --test --ascii
```

| Корень | Результат |
| --- | --- |
| `A` | `A → B → D` и `A → C → D`, одна общая вершина `D` |
| `E` | Замкнутая цепочка `E → F → G → E` |
| `H` | Одиночная вершина |

## Сравнение с npm

CLI строит граф имён из поля `dependencies` манифеста `latest`
для каждой вершины. Npm выбирает конкретные версии по записанным
диапазонам. Когда нужная версия отличается от `latest`, у неё могут
быть другие транзитивные зависимости. Также npm учитывает типы
зависимостей, например peer и optional, и раскладку установки.

Сверка с опубликованными `package-lock.json`:

| Пакет | Граф CLI | Дерево npm по lockfile | Порядок CLI |
| --- | --- | --- | --- |
| `is-odd` | `is-odd → is-number` | `is-odd@3.0.1 → is-number@6.0.0` | `is-number → is-odd` |
| `hasown` | `hasown → function-bind` | `hasown@2.0.4 → function-bind@1.1.2` | `function-bind → hasown` |
| `is-number` | `is-number` | `is-number@7.0.0` | `is-number` |

У `is-odd@3.0.1` объявлен диапазон `^6.0.0`. Npm ставит
`is-number@6.0.0`, а CLI читает манифест `is-number@7.0.0` по
тегу `latest`. В этом примере рёбра совпадают, так как обе версии
`is-number` без зависимостей.

- [NpmNix — is-odd и обе версии is-number](https://github.com/fzakaria/NpmNix/blob/main/package-lock.json)
- [Apache Pinot — hasown и function-bind](https://apache.googlesource.com/pinot/+/HEAD/pinot-controller/src/main/resources/package-lock.json)
- [Документация npm ls](https://docs.npmjs.com/cli/ls/)

Для проверки командой npm нужны установленный npm и доступ к реестру.
Скрипт ниже запускается из корня проекта и ставит каждый пакет в
отдельный временный каталог. Параметр `--ignore-scripts` отключает
скрипты установки. Npm используется только для сравнения.

```sh
for package in is-odd hasown is-number; do
    ./run.sh --package "$package" --repo https://registry.npmjs.org --order
    ./run.sh --package "$package" --repo https://registry.npmjs.org --ascii
    (
        work_dir=$(mktemp -d)
        trap 'rm -rf "$work_dir"' EXIT
        cd "$work_dir" || exit 1
        npm init -y >/dev/null &&
        npm install --ignore-scripts --no-audit --no-fund "$package" &&
        npm ls --all
    )
done
```

В среде разработки этой версии проверены локальные сценарии и разбор
HTTP-ответов через подмену запроса. Для сравнения использованы
опубликованные lockfile, поскольку прямой запуск npm и обращения
к публичному реестру здесь недоступны.
