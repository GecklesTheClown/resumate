#!/usr/bin/env python3
"""Assemble resume.tex from data/*.toml + config.toml.

Data files hold plain text (no LaTeX escaping needed) plus one field of
structure (dates, urls, bullet lists...). config.toml picks which profile
/ bullet variants to use and what order sections appear in. This script
does the LaTeX escaping and gluing; edit the .toml files, not this file,
to change resume content.

Usage:
    python3 build.py                       # writes output/resume.tex
    python3 build.py --pdf                 # also compiles to output/resume.pdf
    python3 build.py -o custom/path.tex --pdf
"""
from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "data"

SECTION_TITLES = {
    "profile": "Profile",
    "education": "Education",
    "experience": "Experience",
    "languages_technologies": "Languages and Technologies",
    "projects": "Projects",
    "honours_awards": "Honours and Awards",
    "service": "Service & Volunteering",
    "references": "References",
    "teaching_history": "Teaching History",
    "publications": "Publications",
}

LATEX_SPECIAL = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def esc(text: str | None) -> str:
    """Escape plain text for LaTeX. Data files should contain no raw LaTeX."""
    if not text:
        return ""
    return "".join(LATEX_SPECIAL.get(ch, ch) for ch in text)


def load_toml(path: pathlib.Path) -> dict:
    with path.open("rb") as f:
        return tomllib.load(f)


def load_data(name: str) -> dict:
    return load_toml(DATA / f"{name}.toml")


def render_highlights(bullets: list[str], indent: str = "            ") -> str:
    items = "\n".join(f"{indent}    \\item {esc(b)}" for b in bullets)
    return f"{indent}\\begin{{highlights}}\n{items}\n{indent}\\end{{highlights}}"


def twocolentry(main_lines: list[str], right: str, bullets: list[str] | None) -> str:
    body = " \\\\\n".join(f"            {line}" for line in main_lines)
    out = f"        \\begin{{twocolentry}}{{\n            {right}\n        }}\n{body}\n"
    if bullets:
        out += render_highlights(bullets) + "\n"
    out += "        \\end{twocolentry}"
    return out


def build_header(contact: dict) -> str:
    parts = []
    parts.append(
        r"\mbox{{\footnotesize\faMapMarker*}\hspace*{0.13cm}"
        f"{esc(contact['location'])}}}%"
    )
    parts.append(
        r"\mbox{\hrefWithoutArrow{mailto:" + contact["email"] + "}{"
        r"{\footnotesize\faEnvelope[regular]}\hspace*{0.13cm}"
        f"{esc(contact['email'])}}}}}%"
    )
    if contact.get("phone"):
        tel = "".join(ch for ch in contact["phone"] if ch.isdigit() or ch == "+")
        parts.append(
            r"\mbox{\hrefWithoutArrow{tel:" + tel + "}{"
            r"{\footnotesize\faPhone*}\hspace*{0.13cm}"
            f"{esc(contact['phone'])}}}}}%"
        )
    if contact.get("linkedin_url"):
        parts.append(
            r"\mbox{\hrefWithoutArrow{" + contact["linkedin_url"] + "}{"
            r"{\footnotesize\faLinkedinIn}\hspace*{0.13cm}"
            f"{esc(contact.get('linkedin_label', ''))}}}}}%"
        )
    sep = "\n        \\kern 0.25 cm%\n        \\AND%\n        \\kern 0.25 cm%\n        "
    return "        " + sep.join(parts)


def render_profile(cfg: dict) -> str:
    data = load_data("profile")
    variant = cfg.get("profile", {}).get("variant", data.get("active", "research"))
    text = " ".join(data["variants"][variant]["text"].split())
    return f"        \\begin{{onecolentry}}\n{esc(text)}\n        \\end{{onecolentry}}"


def render_education(cfg: dict) -> str:
    data = load_data("education")
    blocks = []
    for e in data["entries"]:
        right = f"{esc(e['start'])} -- {esc(e['end'])}"
        main = [f"\\textbf{{{esc(e['degree'])}}}, {esc(e['institution'])}"]
        blocks.append(twocolentry(main, right, e.get("details")))
    return "\n\n        \\vspace{0.2 cm}\n\n".join(blocks)


def render_experience(cfg: dict) -> str:
    data = load_data("experience")
    overrides = cfg.get("experience_bullets", {})
    blocks = []
    for e in data["entries"]:
        variant = overrides.get(e["key"], e.get("default_bullet_variant"))
        bullets = e["bullets"][variant]
        right = f"{esc(e['location'])}\n\n        {esc(e['start'])} -- {esc(e['end'])}"
        main = [f"\\textbf{{{esc(e['title'])}}}, {esc(e['organization'])}"]
        blocks.append(twocolentry(main, right, bullets))
    return "\n\n        \\vspace{0.2 cm}\n\n".join(blocks)


def render_languages_technologies(cfg: dict) -> str:
    data = load_data("languages_technologies")

    def tier_lines(label: str, tiers: dict) -> str:
        lines = [f"\\textbf{{{esc(label)}}}"]
        bullets = []
        if tiers.get("experienced"):
            bullets.append("Experienced: " + ", ".join(tiers["experienced"]))
        if tiers.get("familiar"):
            bullets.append("Familiar: " + ", ".join(tiers["familiar"]))
        out = f"        \\begin{{twocolentry}}{{\n        }}\n"
        out += "\n".join(f"            {l}" for l in lines) + "\n"
        out += render_highlights(bullets) + "\n"
        out += "        \\end{twocolentry}"
        return out

    coding = tier_lines("Coding Languages", data["coding"])
    tech = tier_lines("Technologies", data["technologies"])
    return coding + "\n\n        \\vspace{0.2 cm}\n\n" + tech


def render_projects(cfg: dict) -> str:
    data = load_data("projects")
    blocks = []
    for e in data["entries"]:
        if e.get("url"):
            title = f"\\href{{{e['url']}}}{{{esc(e['title'])}}}"
        else:
            title = esc(e["title"])
        main = [f"\\textbf{{{title}}}"]
        if e.get("organization"):
            main[0] += f", {esc(e['organization'])}"
        if e.get("subtitle"):
            main.append(esc(e["subtitle"]))
        if e.get("supervisors"):
            main.append(esc(e["supervisors"]))
        blocks.append(twocolentry(main, esc(e["date"]), e.get("bullets")))
    return "\n\n        \\vspace{0.2 cm}\n\n".join(blocks)


def render_honours_awards(cfg: dict) -> str:
    data = load_data("honours_awards")
    lines = " \\\\\n             ".join(esc(e) for e in data["entries"])
    return f"        \\begin{{onecolentry}}\n             {lines}\n        \\end{{onecolentry}}"


def render_service(cfg: dict) -> str:
    data = load_data("service")
    blocks = []
    for e in data["entries"]:
        main = [f"\\textbf{{{esc(e['title'])}}}, {esc(e['organization'])}"]
        blocks.append(twocolentry(main, esc(e["date"]), e.get("bullets")))
    return "\n\n        \\vspace{0.2 cm}\n\n".join(blocks)


def render_references(cfg: dict) -> str:
    data = load_data("references")
    show_phone = cfg.get("references", {}).get("show_phone", False)
    blocks = []
    for e in data["entries"]:
        main = [f"\\textbf{{{esc(e['name'])}}}, {esc(e['title'])}"]
        details = [esc(e["affiliation"])]
        if show_phone and e.get("phone"):
            details.append(f"Phone: {esc(e['phone'])}")
        details.append(f"Email: {esc(e['email'])}")
        blocks.append(twocolentry(main, esc(e["relation"]), details))
    return "\n\n        \\vspace{0.2 cm}\n\n".join(blocks)


YEAR_RANK = {"Masters": 4, "3rd Year": 3, "2nd Year": 2, "1st Year": 1}


def render_teaching_history(cfg: dict) -> str:
    data = load_data("teaching_history")
    units = sorted(
        data["units"],
        key=lambda u: (-YEAR_RANK.get(u["year"], 0), u["code"]),
    )
    blocks = []
    for u in units:
        main = [f"\\textbf{{{esc(u['code'])}}} --- {esc(u['name'])}"]
        bullets = [u["description"]]
        if u.get("semesters_taught"):
            bullets.append("Semesters taught: " + ", ".join(u["semesters_taught"]))
        blocks.append(twocolentry(main, esc(u["year"]), bullets))
    return "\n\n        \\vspace{0.2 cm}\n\n".join(blocks)


def render_publications(cfg: dict) -> str:
    data = load_data("publications")
    blocks = []
    for e in data["entries"]:
        citation = (
            f"{esc(e['authors'])} ``{esc(e['title'])}'' "
            f"{esc(e['venue'])}, {esc(e['year'])}."
        )
        bullets = [citation] + [esc(b) for b in e.get("bullets", [])]
        items = "\n".join(f"                \\item {b}" for b in bullets)
        block = (
            "        \\begin{samepage}\n"
            f"            \\begin{{twocolentry}}{{\n                {esc(e['status'])}\n            }}\n"
            f"            \\begin{{highlights}}\n{items}\n            \\end{{highlights}}\n"
            "            \\end{twocolentry}\n"
            "        \\end{samepage}"
        )
        blocks.append(block)
    return "\n\n        \\vspace{0.2 cm}\n\n".join(blocks)


RENDERERS = {
    "profile": render_profile,
    "education": render_education,
    "experience": render_experience,
    "languages_technologies": render_languages_technologies,
    "projects": render_projects,
    "honours_awards": render_honours_awards,
    "service": render_service,
    "references": render_references,
    "teaching_history": render_teaching_history,
    "publications": render_publications,
}


def build_body(cfg: dict) -> str:
    parts = []
    for section in cfg["sections"]:
        name = section["name"]
        title = section.get("title", SECTION_TITLES[name])
        body = RENDERERS[name](cfg)
        chunk = ""
        if section.get("newpage_before"):
            chunk += "    \\newpage\n\n"
        chunk += f"    \\section{{{esc(title)}}}\n\n{body}\n"
        parts.append(chunk)
    return "\n".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", default=str(ROOT / "output" / "resume.tex"))
    parser.add_argument("--pdf", action="store_true", help="also compile with pdflatex")
    args = parser.parse_args()

    cfg = load_toml(ROOT / "config.toml")
    contact = load_data("contact")

    template = (ROOT / "template.tex").read_text()
    tex = template.replace("%%NAME%%", esc(contact["name"]))
    tex = tex.replace("%%CONTACT_LINE%%", build_header(contact))
    tex = tex.replace("%%BODY%%", build_body(cfg))

    out_path = pathlib.Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(tex)
    print(f"wrote {out_path}")

    if args.pdf:
        result = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", out_path.name],
            cwd=out_path.parent,
            capture_output=True,
            text=True,
        )
        # run twice for the page-count/footer references (lastpage) to settle
        if result.returncode == 0:
            result = subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", out_path.name],
                cwd=out_path.parent,
                capture_output=True,
                text=True,
            )
        if result.returncode != 0:
            print(result.stdout[-4000:])
            print(result.stderr[-2000:])
            return 1
        print(f"wrote {out_path.with_suffix('.pdf')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
