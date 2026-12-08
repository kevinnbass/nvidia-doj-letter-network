<!-- The acts census's written search rule, as written before its first fetch, with its dated amendments. File names of the search's working files are cut; the rule is as written. What the independent reader of the census found is in record/ACTS_CENSUS_AUDIT.md. -->

# SEARCH RULE: the acts of the eight bodies, counted by one written search

Written before any page was fetched for this census (the time this file was first written: 2026-12-07T22:05:45Z). Anything added after the first fetch is in the section "Amendments" at the end, each with its time and
its reason; nothing above that section is changed after the first fetch.

## 1. What is counted
The figure's own rule, word for word (not changed here):
"A body is drawn when a paper, brief, letter or article it published under its own name meets the rule for an act below, or its staff signed the Nov. 18 letter with the body named beside the signature; pieces it reposted are drawn too when they meet the same rule, marked as reposts." "An act is drawn when its saved page names Nvidia or an Nvidia chip and takes a side against selling it to China, letting it reach China, or letting Chinese firms rent it through the cloud, and asks for none of these."

The eight bodies, as Coefficient Giving's grant list names them: 80,000 Hours; Centre for the Governance of AI;
Institute for AI Policy and Strategy; Institute for Progress; Center for a New American Security; Foundation for
American Innovation; Americans for Responsible Innovation; Council on Foreign Relations.

## 2. The window
Oct. 1, 2023 to Dec. 5, 2026, both days included, by the date the page itself prints (its visible date line; where
the visible line prints day and month only, the year from the page's own `<time datetime>`, `article:published_time`
or JSON-LD `datePublished`). A page that prints no date is kept as a candidate with date "none printed" and the date
its own metadata gives, and that is said in its row. A page's date is the date of its own posting on the body's site;
for a repost, the first-run date is added where the page prints it. "Since Oct. 29" means printed date 2026-10-29 or
later.

## 3. The terms
Matched in the page's VISIBLE text (HTML with `<head>`, `<script>`, `<style>`, `<noscript>`, `<template>`, `<svg>`
and every `<meta>` removed; site navigation, header and footer kept, so a term in a menu is a hit and is read away
at reading; a PDF's text layer by `pdftotext -layout`), whatever their case, as whole words (Python regular
expressions with `re.IGNORECASE`; `\b` at both ends):
- `nvidia` (also matches "NVIDIA's");
- `h20` (does not match "H200", which is its own term); `h200`; `h100`; `a800`; `h800`; `blackwell`; `b30a`; `b20`;
  `gb200`; `gb300`;
- `ai chips?` (the singular too) together with `china` anywhere on the same page;
- `chip smuggling`;
- `export controls?` together with `nvidia` on the same page (a subset of the `nvidia` term; counted for the record).
A page is a candidate when any term hits; for each candidate, the search's working table gives which terms hit and how many times.
Known false friends, kept as candidates and read away: "B20" (the G20's business forum), "Blackwell" as a surname,
"H20" in other senses (water).

## 4. Routes, per body, in this order of preference
For each body: (a) its sitemap (`/sitemap.xml`, `/sitemap_index.xml` and the sitemaps they or robots.txt list);
(b) its own publication index or archive pages, by year or by page; (c) its RSS or Atom feeds; (d) its own site
search for each term; (e) the index of pages the author had already saved from its domains. A later route is used to add pages the earlier ones did not list, or where an earlier
route is missing, refused or does not list dates. Every route used is listed with addresses, fetch times and counts in the search's
working files (not published).

Domains that are each body's own site:
- 80,000 Hours: 80000hours.org; 80000hours.substack.com (80,000 Hours says on that page it is its own: the map's act
  k80.1 is there).
- Centre for the Governance of AI: governance.ai.
- Institute for AI Policy and Strategy: iaps.ai.
- Institute for Progress: ifp.org.
- Center for a New American Security: cnas.org.
- Foundation for American Innovation: thefai.org.
- Americans for Responsible Innovation: ari.us.
- Council on Foreign Relations: cfr.org.
Another channel (a Substack, a Medium, a second domain) counts only where the body's own page says it is its own;
any such channel found is added in the Amendments with the page that says so.

PDFs: a PDF on the body's own domain that an enumerated page in the window links to is enumerated too (one hop),
because letters and papers are often PDFs behind a short landing post (the map's ARI letters are PDFs on ari.us).
PDFs the sitemap lists directly are enumerated by (a).

The Nov. 18, 2026 letter: it is posted on ari.us (found by ARI's enumeration). Its signature block is read once; each
of the eight bodies named beside a signature there gets one act ("staff signature on the Nov. 18 letter"), as the map
counts it. Signatures on other coalition letters count for the body that posted the letter as itself only (the
figure's rule), and are listed, not counted, for co-signing bodies.

Bodies with tens of thousands of pages (Council on Foreign Relations, Center for a New American Security): only the
site's own sections that carry analysis are enumerated: articles, blog posts, reports, briefs, commentary (including
reposts), insights pieces, testimony, letters and press releases. Not enumerated there: events, podcasts and video
pages, people and expert pages, "in the news" pages (staff quoted by other outlets), topic and region landing pages,
job pages, and the like. The exact section paths enumerated and not enumerated are written in the Amendments as soon
as the sitemaps show them, before any page of those bodies is screened.

Pre-filter by sitemap date: where a sitemap gives a `lastmod` for a page and it is earlier than 2023-10-01, the page
is not fetched (a page last changed before the window opened cannot have been published in it). A page with no
`lastmod`, or a later one, is fetched and dated by its own printed date.

Duplicates: one address per page after removing the scheme, `www.`, the fragment, tracking queries and the trailing
slash; a page reachable under two addresses is screened once and its other address recorded.

## 5. Fetching
Each body's own site only, with curl, at most one request every two seconds to a site, client name
"research-fetch/1.0", no other identifying header, nothing about the user or this project in any address or query.
robots.txt is saved first and obeyed for every path fetched (a disallowed path is not fetched; it is listed). A site
that answers 403, 429 or a challenge page to automated requests is stopped for the rest of the run, said so, and its
pages are taken from the author's saved copies and the Internet Archive. Before saving any page, its
address is looked up among the pages already saved; a page already held
with status 200 is not fetched again: its saved copy is screened. Each fetched page is saved
with its body, its visible text, and a meta file (address, final address, fetch time UTC,
HTTP status, sha256 of the body).

## 6. Reading
Every candidate is read (the page, not only the hit: its title, its byline and date lines, any "originally
published" or "views of the authors" note, its opening, every passage around a hit, and its closing asks; a page
whose hits sit near a stand is read whole). Verdicts, under the act rule:
- IN: own piece; repost (with where it first ran); a letter or coalition letter the body posted and signed as
  itself; a staff signature on the Nov. 18 letter with the body named.
- OUT, with the reason in the rule's own terms: names Nvidia only in passing with no side; reports without taking a
  side; argues for selling or for renting (also listed in `record/inputs/acts_other_side.tsv` with its quotation); about another country;
  a duplicate of another row; an events or jobs page; staff quoted elsewhere; names neither Nvidia nor an Nvidia chip;
  outside the window; not the body's own page.
- The route of an IN act: sale or export; smuggling or diversion; renting through the cloud; the letter.
The stand sentence is quoted exactly from the saved visible text (straight quotation marks; curly ones in the page
are straightened on both sides before matching).

## 7. What this rule cannot see (the count is a floor for what it can see)
PDF-only papers with no page on the body's own site linking to them and not listed in its sitemap; pages behind a
login or a paywall; podcasts and video without a written page; social posts (X, LinkedIn, Bluesky); pieces by the
bodies' staff in other outlets that the body did not repost on its own site; staff quoted in the press; letters
signed by staff but posted only by another body (other than the Nov. 18 letter); pages a site removed before this
fetch and that its sitemap no longer lists (the Archive is not swept for removed pages); pages whose sitemap
`lastmod` is wrong (earlier than their publication); images of text without a text layer (no local OCR is run);
sections of CFR and CNAS not enumerated (listed in the Amendments); anything a site refused.

## Amendments (each written after the first fetch, with its time and reason)

### A1, 2026-12-07T22:18:17Z (after robots.txt and the sitemaps were fetched; before any page was screened)
(The independent reader of the census found that 470 content pages had been fetched and screened by script by this time, the first at 22:15:39Z: the claim "before any page was screened" is wrong by 2 minutes 38 seconds. A1 changes routes and sections, not the act rule. record/ACTS_CENSUS_AUDIT.md.)
- Subdomains of a body's own domain are its own site: `policygradients.thefai.org` (the Foundation for American
  Innovation's Substack, on its own domain), `cdn.governance.ai` (GovAI's PDFs), `static.cfr.org` and other `*.cfr.org`
  file hosts, `interactives.cnas.org`. CNAS's file store `s3.amazonaws.com/files.cnas.org/documents/` is not
  enumerated from the sitemap (1,010 addresses); a CNAS PDF is reached one hop from a landing page in the window.
- Address dates: a post whose address carries `/YYYY/MM/` (80,000 Hours' blog) earlier than 2023-10 is not fetched
  (the address prints its month of publication).
- Listing pages (author, category, tag, topic, `/page/N`) and staff pages are index pages: used to find pieces, not
  screened as pieces. IAPS pages outside `/research/` and `/news/` (staff pages, fellowship pages) are screened and
  read if a term hits, marked "other".
- ari.us asks for `Crawl-delay: 10` in its robots.txt: obeyed (one request every 10 seconds).
- Site search (route d) is disallowed by robots.txt at cfr.org (`/search`), iaps.ai (`/search`) and 80000hours.org
  (`/search/`): not used there.
- GovAI has no sitemap (`/sitemap.xml` and `/sitemap_index.xml` answer 404): route (b), its own listings
  `/research` (two pages), `/analysis` and `/updates`, plus its feed `/post/rss.xml` (route c).
- CNAS sections enumerated (from its sitemap, sitemap `lastmod` 2023-10-01 or later): `publications/commentary`,
  `publications/reports`, `publications/cnas-insights`, `publications/congressional-testimony`, `publications/blog`,
  `publications/book`, `press/press-release`, `press/press-note`, `press/noteworthy`. Not enumerated:
  `press/in-the-news` (staff quoted elsewhere; 1,753 addresses in the window by lastmod), `publications/podcast`,
  `publications/video`, `publications/transcript` (events), `events`, `people`, `research/*` program pages, `careers`,
  `pages`.
- CFR's sitemap is one file per day; every day from 2023-10-01 to the latest is read (a page appears under a day on or
  after its publication). The CFR sections are listed in A2 once the walk ends.
- Saved copies: listing pages and sitemaps are fetched fresh as dated snapshots; a content page already saved with
  status 200 is not fetched again: its saved copy is screened and
  its saved copy recorded in the page's meta file.
- Printed date, by script: the page's metadata date (JSON-LD `datePublished`,
  `article:published_time`, `<time datetime>`) when the visible text prints the same date; else the first date the
  visible text prints in its first 6,000 characters; else the metadata date printed as day and month only (IAPS);
  else the metadata date alone, said so. Every candidate's date is checked at reading, and pages with a term whose
  date falls outside the window or is missing are listed and read for their date (A future deadline or an event date
  can come first in a page's head).
- Stand sentences are matched against the page's flat text: its visible text with lines joined by spaces, whitespace
  collapsed and curly quotation marks straightened (for a PDF, the same of both the `-layout` and the plain text).

### A2, 2026-12-07T22:38:42Z (after CFR's sitemaps were read; before any CFR page was screened)
- CFR sections enumerated (from its daily sitemaps, 2023-10-01 to 2026-12-07, and the section sitemaps they list):
  `articles` (CFR files its former blog posts, op-eds, briefs and testimony as articles), `reports`,
  `backgrounders`, `books`. Not enumerated: `event` and `event-series` (events), `podcasts`, `bios` and
  `experts` (people), `education` (CFR Education), `keywords`, `regions`, `topics` and `series` (landing pages),
  `global-conflict-tracker` and other interactives, `blogs` (blog landing pages), `programs`. Counts are in
  the search's working files.
- CFR's pages are fetched first and read for text, date and terms in a second pass on the saved bodies (the same
  code), so the request pace is not slowed by processing.
- Reading order is set by a script: pages whose own text (without lines the site repeats on 5 or
  more pages) names no Nvidia name or chip; pages that name one with no sentence joining chips, exports or China to a
  stance word; pages with such a sentence; pages with a sentence for access. Every candidate still gets a verdict,
  and the sheets the reader read are the script's output.

### A3, 2026-12-07T22:53:12Z (the recall control: the rule as first written does not reach four of ARI's letters on the map)
ARI's letters of July 28, 2025 and Aug. 7, 2025 (acts ari.2 and ari.3) are linked from its press releases through
WordPress attachment pages that its sitemap does not list, and its letters of Feb. 20, 2026 and Nov. 30, 2026 (ari.5,
ari.7) are linked from no page the routes listed. The rule is extended for ari.us, and the census run again for it:
- route (b), its own index of uploaded files: the WordPress media list `https://ari.us/wp-json/wp/v2/media` (PDFs
  uploaded on or after 2023-10-01, every page); a PDF that prints no date is dated by its upload date there, said so;
- route (d), its own site search `https://ari.us/?s=<term>` for each search term, every results page;
- a page on ari.us that an ARI piece in the window links to from its text and that no route listed (an attachment
  page), and the PDFs that page links.
The other seven bodies' acts on the map were all reached by the first routes, so the extension is not applied to them;
that is a limit of the rule (PDF letters with no linking page on those sites are not seen).

### A4, 2026-12-08T00:29:43Z (written after the reading: how the act rule was applied, so that another reader can repeat it)
(The independent reader of the census notes that A4 records calls already made at reading, not a rule fixed in advance.)
- Names Nvidia: Nvidia or an Nvidia chip appears in the page's own text (not only in a box of links to other pages, a
  menu, or a cited title). Takes a side: the page asks for, or plainly judges for, keeping Nvidia-class chips from China
  by sale, smuggling or cloud renting (an ask, a recommendation, "a mistake", "erode the advantage"); the Nvidia name need
  not stand in the same sentence. Where the name and the side stand in different parts of a roundup, or Nvidia is named
  only as context, the act is IN and marked "weak" in its note.
- Left OUT, each with its reason: interviews (any side is the guest's); pages that carry only an excerpt without the
  side; an Nvidia chip named only as a unit of measure (H100-equivalents); only in a cited title; reports and news
  briefs that set out both sides; a side on another matter (chipmaking equipment, model distillation, antitrust, Taiwan).
- Duplicates: a landing page and its PDF are one act (counted on the page that names Nvidia and carries the side, the
  other OUT as a duplicate); a press release that only announces a letter is a duplicate of the letter; two uploads of
  the same document are one. A PDF act takes the date printed on the page that links it when the PDF's own first date is
  a cited date; a PDF that prints no date (three at ARI) takes its upload date in ARI's media list, said so.
- Co-signatures: staff of IFP, FAI, CNAS and CFR who co-signed ARI's July 28, 2025 and Feb. 20, 2026 letters are listed as
  OUT rows (the figure's rule counts only the Nov. 18 letter's signatures for the signer's body).
- Hosts that answer 404 for robots.txt (cdn.governance.ai, static.cfr.org, cdn.cfr.org) have no rules and were fetched;
  ari.us/xmlrpc.php answering 403 was not a refusal of the site (pages before and after answered 200).
