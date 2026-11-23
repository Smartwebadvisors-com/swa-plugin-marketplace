"""Render the owner dashboard from a reviewed checkout into a release directory."""

import argparse
from pathlib import Path
from shutil import copyfile


def build(destination: Path) -> None:
    source = Path(__file__).resolve().parent
    html = (source / "index.html").read_text(encoding="utf-8")
    replacements = {
        '<html lang="en">': '<html lang="en" data-bga-environment="production">',
        '<head>': '<head><meta name="referrer" content="no-referrer">',
        '<span class="pill">Private staging preview</span>': "",
        '<div class="notice"><strong>Secure access is being connected.</strong><p>Sign-in uses Auth0. Client data is shown only after the protected API validates the access token and workspace.</p></div>': "",
        'Authentication is being prepared.': 'Sign in with your work Google account.',
        'Staging artifact only. Do not deploy until Auth0 token, workspace authorization, API routing, and isolation tests pass.': 'Private workspace for Smart Web Advisors.',
    }
    for original, replacement in replacements.items():
        if html.count(original) != 1:
            raise ValueError("Dashboard template changed; review the production substitutions")
        html = html.replace(original, replacement, 1)
    destination.mkdir(parents=True, exist_ok=False)
    (destination / "index.html").write_text(html, encoding="utf-8", newline="\n")
    copyfile(source / "app.js", destination / "app.js")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New directory for the production dashboard")
    build(parser.parse_args().destination)
