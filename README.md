# resumate

A data-driven LaTeX resume: content lives in small TOML files, a Python
script assembles them into a `.tex` file (and optionally compiles it to
PDF). The goal is to separate *what you did* from *how it's laid out*, so
tailoring a resume for a specific role is a config edit, not a rewrite.

## Layout

```
data/            one TOML file per resume section (education, experience, ...)
config.toml      picks variants, bullet phrasings, and section order
template.tex     static LaTeX preamble/environments -- rarely needs editing
build.py         reads config + data, escapes text for LaTeX, writes output/resume.tex
```

Each data file holds plain text -- no LaTeX escaping needed, `build.py`
handles that. Several files (`profile.toml`, `experience.toml`) support
multiple named variants of the same content (e.g. a longer and a shorter
profile summary, or two phrasings of the same job) so you can keep every
version you've ever written in one place and just pick which one is
active via `config.toml`.

## Requirements

- [uv](https://docs.astral.sh/uv/) for the Python environment (stdlib only, no third-party packages)
- A LaTeX distribution with `pdflatex` for `--pdf` output (tested against TeX Live; needs `titlesec`, `paracol`, `fontawesome5`, `sourcesanspro`, `eso-pic`, `changepage`, `needspace`)

## Usage

```bash
uv run build.py            # writes output/resume.tex
uv run build.py --pdf      # also compiles output/resume.pdf
uv run build.py -o custom/path.tex --pdf
```

## Tailoring a resume

1. Edit `config.toml`: pick a `[profile]` variant, pick bullet variants
   per experience entry, reorder or drop `[[sections]]`, toggle whether
   referee phone numbers show.
2. Re-run `uv run build.py --pdf`.

Only touch `data/*.toml` when the underlying facts change (new job, new
project, a new phrasing you want to keep around) -- not for one-off
tailoring.

## Adding a new section

1. Add `data/<name>.toml`.
2. Add a `render_<name>(cfg)` function in `build.py` that returns a LaTeX
   string, and register it in `RENDERERS`.
3. Add the section's display title to `SECTION_TITLES` (or set `title =`
   per-use in `config.toml`).
4. Add `[[sections]] name = "<name>"` to `config.toml`.

The data in this repo is placeholder content showing the expected shape
of each file -- replace it with your own before building.
