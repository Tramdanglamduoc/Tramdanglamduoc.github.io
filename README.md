# Tramdanglamduoc.github.io

Personal website of Trần Ngọc Bảo Trâm, built with Jekyll and served by GitHub Pages.

## Editing content

Most content lives in `_data/`, so updates rarely need HTML:

| File | What it holds |
|---|---|
| `_data/stations.yml` | Lab stations on the homepage and the navbar tabs (same list, same order) |
| `_data/projects.yml` | Project cards: problem → method → result |
| `_data/hackathons.yml` | Hackathons on the Projects page |
| `_data/publications.yml` | Selected and earlier publications |
| `_data/repos.yml` | Open Science page |
| `_data/illustrations.yml` | Illustrations gallery (page hidden for now) |

Pages: `index.html`, `about.html`, `projects.html`, `publications.html`, `blogs.html`, `open-science.html`, `media.html`, plus `talks.html` and `illustrations.html`, which are hidden with `published: false`.

A page shows its lab figure on the left when its front matter has `figure: <slug>`.

Set `orcid`, `instagram` and `cv` in `_config.yml` when they're ready.

## Lab figures

`assets/img/lab/<slug>.webp` are the objects that light up on hover and appear beside each page, and `front-<slug>.webp` holds whatever stands in front of a station (like the people in front of the chalkboard), so it stays in front of the glow. They are cut from the vector (EPS) illustration by `tools/lab_layers.py`, and the positions in `_data/stations.yml` match those files, so regenerate both together if the artwork changes. Hover and clicks follow each figure's real outline (see `_includes/lab.html`).

## Run locally

```bash
gem install jekyll
jekyll serve
```

## Credits

- Lab illustrations: macrovector on Freepik
- The idea of navigating a site through one illustrated scene comes from Cecilia Baldoni's website
