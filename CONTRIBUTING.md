# Contributing

Bug reports, feature requests, and pull requests are welcome on [GitHub](https://github.com/saemeon/busdayaxis/issues).

## Development setup

```bash
git clone https://github.com/saemeon/busdayaxis
cd busdayaxis
uv sync --group dev
```

Pre-commit hooks are managed with [prek](https://github.com/j178/prek). After you install the dev dependencies, run `prek install` once; then they run on every `git commit`.

## Running tests

```bash
uv run pytest
```

## Building docs

```bash
uv sync --group doc
uv run sphinx-build -W -b dirhtml docs docs/_build/dirhtml
python -m http.server -d docs/_build/dirhtml
```
