# Assets

| File | What it is |
|---|---|
| `assets/hero.svg` | Banner with desk illustration |
| `assets/about.svg` | About Me |
| `assets/tools.svg` | Skills, with logos embedded in the file |
| `assets/project-*.svg` | Project cards. `project-mental-health.svg` is a spare and is not shown |
| `assets/achievements.svg`, `certifications.svg` | Achievement and certificate cards |
| `assets/btn-*.svg`, `title-*.svg`, `footer.svg` | Buttons, section headings and footer |
| `assets/stats/*.svg` | Statistic cards, rewritten by the GitHub Action |
| `scripts/update_stats.py` | Draws the statistic cards from the GitHub API |
| `.github/workflows/update-stats.yml` | Runs the script daily |

**Editing:** open an SVG in a text editor and change the text. Keep `&` written as `&amp;`, `<` as `&lt;`.
The description in the README `alt` text should be updated to match.

**Font and motion:** Times New Roman (devices without it use their serif font). Animation is CSS inside the SVGs and stops if the viewer asks for reduced motion. The views badge keeps its own font.

**Palette:** lavender `#B99AE8`, light purple `#E9DDFC`, soft white `#FBF8FF`, deep purple `#6841A5`, text `#30204F`, with pink, mint and blue tints.

**Logo credits:** technology logos from [Devicon](https://devicon.dev) (MIT); Power BI and Excel from [Simple Icons](https://simpleicons.org) 9.21.0 (CC0).
Logos are trademarks of their owners. SQL, Power Query and DAX use simple generic symbols, not official logos. All other artwork is original.

**Only external image:** the profile views badge from komarev.com.
