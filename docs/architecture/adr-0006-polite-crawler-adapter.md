# ADR 0006: Polite Config-Driven Crawler Adapter & Source Registry (Phase 6)

## Status
Accepted / In Progress (Supercedes strict "APIs only" clause of Rule R7 with strict Polite Crawler Invariants)

## Context
Meridian Life Layer connects students and alumni with career opportunities beyond institutional campus placement. While Arbeitnow, Remotive, and Hacker News provide initial tech jobs via public APIs, much local and regional hiring (especially in Tier-2/Tier-3 towns, public sector undertakings, universities, and small employers) occurs on employers' own career pages and public recruitment portals. 

Large aggregators (LinkedIn, Indeed, Naukri) restrict automated access and require login. However, employers' own career pages actively publish open `schema.org/JobPosting` JSON-LD to be indexed by Google Jobs, and public sector recruitment notices are published openly for civic dissemination.

Rule R7 previously stated:
> "R7. No scraping of sites that disallow it. Only permitted public APIs and feeds. Do not build LinkedIn or Indeed scrapers."

To allow crawling employer career pages without opening the door to hostile scraping, stealth proxies, or terms-of-service violations, Rule R7 is formally updated with four non-negotiable operational invariants.

---

## The Four Invariants (Revised Rule R7)

1. **Approved Sources Only (Human Approval Gate)**
   - Every source requires an immutable registry record containing:
     - Canonical root URL and career entrypoints
     - `robots.txt` verdict and last verification timestamp
     - Terms of Service review notes, reviewer name, and review timestamp
     - `approved: true/false` flag
   - The crawler **strictly refuses** to fetch or index any unapproved or unreviewed source.
   - Automated discovery only *proposes* sources for human review; it never activates them autonomously.

2. **Polite by Default (Respectful Ingestion)**
   - Obeys `robots.txt` rules and crawl delays; re-checks daily.
   - Identifies itself transparently with a distinct User-Agent containing an operator contact URL:
     `User-Agent: MeridianLifeBot/1.0 (+https://meridian.life/bot; bot@meridian.life)`
   - Strictly enforces per-domain rate limits (e.g. max 1 request per 2–5 seconds) and a daily page budget per domain.
   - Employs conditional HTTP requests (`If-Modified-Since`, `ETag`) to avoid re-fetching unchanged content.

3. **A Block is a Stop Sign (Zero Evasion)**
   - Upon encountering HTTP 403 (Forbidden), 429 (Too Many Requests), or CAPTCHA challenges, the source's circuit breaker trips to `OPEN` immediately and emits an operator alert.
   - **Zero stealth**: No rotating residential proxies, no browser spoofing plugins, no anti-bot bypass, and zero access to login-gated pages. `playwright-stealth` is discarded.

4. **Public Data Only, Minimum Stored (DPDP Act 2023 Compliance)**
   - Individual recruiters' names, direct phone numbers, and personal email addresses are never extracted or stored.
   - Only public job specifications are retained: title, company name, location/town, short excerpt/description, required skills, salary ranges, and a direct link to the original employer posting.

---

## Architecture: Placement in Market Service

The crawler is implemented as a pluggable adapter within the Market Service (`Job_Data_Orchestration`):
- **Reuses Existing Infrastructure**:
  - `IngestionOrchestrator`: Schedules and executes crawl runs.
  - `Deduplicator`: Normalizes canonical URLs, computes content fingerprints, and checks cross-source collision keys.
  - `SkillEnricher`: Maps raw job text against the 200+ canonical tech skill taxonomy.
  - `CircuitBreaker`: Enforces circuit breaker state transitions on HTTP errors.
  - `RawIngestion`: Archives the raw fetched HTML/JSON for offline audit and replay.
  - `Prometheus Metrics`: Exports crawl durations, page fetches, and quarantine rates.

---

## Extraction Hierarchy (Cheapest & Most Reliable First)

1. **Direct Public Feed / ATS API**: Leveraged if the employer uses an open ATS (e.g. Ashby, Greenhouse, Lever, Workday open API).
2. **JSON-LD (`schema.org/JobPosting`)**: Extracts structured metadata embedded by the employer for search engines.
3. **RSS / XML Sitemap with Per-Page Parsing**: Crawls listed active job URLs.
4. **Config-Driven CSS/XPath Selectors**: Declarative YAML configuration defining container and field selectors for plain HTML.
5. **LLM Extraction Fallback (Optional & Guarded)**: Emits candidate data only when structured parsers fail; must strictly pass `BatchValidator` schema and confidence checks.

---

## Town-Level Location Gazetteer

To resolve employment opportunities to specific towns and districts:
- A local gazetteer file maps: `PIN Code` -> `Town` -> `District` -> `State` -> `Coordinates` -> `Known Aliases`.
- Resolution priority:
  1. Exact 6-digit Indian PIN Code match.
  2. Exact town / city name or known alias match.
  3. If ambiguous, store raw location string with `location_confidence: 0.3` without hallucinating or guessing.

---

## Source Health, Drift & Quarantine

When an employer updates their site layout:
- If a crawl run yields an item count drop > 50% relative to rolling average or duplicate/invalid rate > 30%:
  - The source is placed in `quarantined` status.
  - An operator notification is generated with before-and-after raw page snapshots.
  - Selector repairs are proposed and must be human-approved; approved snapshots become regression tests.
