# Jobs

A personal daily feed of founding, tech and part-time jobs that can be done from the Philippines. No server, no database: a scheduled GitHub Action scrapes the sources, scores the jobs and publishes a static page on GitHub Pages.

## Setup, once

1. Create a public GitHub repo and push this code to it.
2. Settings > Pages > Source: **GitHub Actions** (not "Deploy from a branch").
3. Actions tab > Scrape jobs > Run workflow.

## Run locally

```
pip install -r requirements.txt
python -m scraper.run
python -m pytest tests
python -m http.server 8765 --directory docs
```

Then open http://localhost:8765.

## Change what ranks

Edit `scraper/profile.json`: one line each for `min_fit`, `min_monthly_php`, `roles`, `stack`, `rates_to_php`. The rates are fixed numbers: update them by hand now and then.

The minimum monthly PHP salary is not in the repo: set it as the repository secret `MIN_MONTHLY_PHP` (Settings > Secrets and variables > Actions, a plain number); locally, set the environment variable of the same name before `python -m scraper.run`. Without it there is no salary floor. The secret must be a repository secret, or an environment secret on the `github-pages` environment, because the job runs in that environment.

## Add a source

Add a module in `scraper/sources/` with `fetch()` and `parse(text)`, a fixture, a test, and one line in `SOURCES` in `scraper/run.py`.

## Sources and credit

- [Himalayas](https://himalayas.app)
- [Hacker News](https://news.ycombinator.com)
- [Jobicy](https://jobicy.com)
- [We Work Remotely](https://weworkremotely.com)
- [Remote OK](https://remoteok.com)
- [Remotive](https://remotive.com)
- [Arbeitnow](https://www.arbeitnow.com)
- [GovJobs.ph](https://govjobs.ph)
- [DOST-ASTI careers](https://asti.dost.gov.ph/transparency/careers/)

Remote OK, Remotive and Jobicy require a link back and their name on each listing: do not remove the "via" link from the cards.
