# Discovery without the OIKOS brand — 15 December 2026

Refs #31. Status: owner-approved publication candidate; runtime reconciled, hosting staging pending. Not deployed. No ranking improvement is claimed.

## Search intent and page mapping

| Queries | Existing destination | Candidate change |
| --- | --- | --- |
| sisustusmaalit, sisustuslaastit | `/` | Material-led title and one visible H1, useful category links, OIKOS retained in supporting text |
| maalikauppa Kaarina, maalikauppa Turku, maaliliike Kaarina | `/contact/` | Unique local title/description/H1 and plain introduction; explicitly located in Kaarina in the Turku area |
| koristelaasti, sisustuslaasti seinään | `/catalog/sisustuslaasti/` | Include both familiar material names in title and heading |
| kalkkimaali, koristemaali, efektimaali, kalkkipinnoite | Corresponding existing category URLs | Add crawlable homepage links without creating competing pages |

This is a qualitative intent map, not a keyword-volume estimate. The shop is
not presented as having an address in Turku. Existing URLs, category membership,
product suitability, prices and order handling are unchanged. The contact form
still uses its existing POST handler and CSRF protection. No new tracking is added.

## Evidence and limits

- The public homepage title still led with OIKOS at review time.
- Contact copy described the importer and its anniversary rather than the local
  shop, and used a generic contact title.
- Search Console confirmed existing discovery through non-brand material queries;
  a single customer's experience does not establish zero generic visibility.
- Indexed business directories still show the previous Asessorinkatu address.
  Directory data is not evidence of the current managed Google Maps profile.
- Google Maps categories, address, opening status and Ads query coverage remain
  unverified. Browser control became unavailable during the audit. No Google
  Business Profile or Ads settings were changed.

Private Search Console counts are deliberately excluded from this public repo.

## Candidate validation

- 25 isolated Django SEO/showroom tests passed on local Python 3.9, including
  rendered two-slide homepage and local contact-page GET coverage.
- SEO metadata and 11-file mobile static validators passed.
- `check --deploy` completed with the six existing isolated-test security
  warnings; this does not verify production settings.
- Diff review: four runtime files only, no migration, dependencies, product-data
  edits, external service calls or new third-party scripts.
- Hosting staging, responsive visual QA, current-runtime projection and
  production smoke remain pending. Required GitHub CI uses Python 3.12.

## Google Business Profile follow-up

Inspect the existing managed profile; do not create a duplicate or add keywords
to the registered/display business name. Verify the paint-store primary category,
exact address/entrance and current visiting arrangements. The separately pending
showroom follow-up in PR #30 records Voivalantie 30 D and visits by appointment
during renovation; do not infer regular hours or a new opening date.

Proposed public description, subject to owner approval and factual verification:

> Deco Paint Finland Oy on maalikauppa ja showroom Kaarinassa, Turun seudulla.
> Valikoimassamme on OIKOS-sisustusmaaleja, kalkkimaaleja, koristelaasteja ja
> efektimaaleja kotiin ja ammattilaisille. Autamme materiaalin ja sävyn valinnassa.
> Tutustu valikoimaan verkkokaupassa ja ota yhteyttä sopiaksesi showroom-käynnistä.

## Release and rollback

1. Review the exact GitHub commit and required CI. Keep this PR a draft until the
   audited runtime sources have been reconciled and closed staging has passed.
2. Compare the four changed runtime files with the actual deployment. Templates
   and `shop/views.py` have known runtime projections; never copy the entire
   recovered checkout over production or overwrite later showroom changes.
3. Apply only the reviewed metadata, homepage and contact changes to a guarded
   release projection from the current runtime. Record old/new SHA-256 values;
   refuse drift. No migrations, CMS writes or collectstatic are needed.
4. On authenticated, noindex staging, test FI/SV/EN continuity, one visible H1,
   title/description/canonical, six category links, contact anchor and form,
   320/390 px and desktop. Preserve appointment-only/address work in PR #30.
5. After separate owner approval, back up only the four runtime targets outside
   the webroot, install the exact reviewed projection, restart the existing app
   and smoke-test homepage/catalog/contact/product/empty checkout. Do not send
   mail or create a synthetic production order/payment.
6. Roll back only those four files from the verified backup after checking that
   they still match the installed hashes. Restart and repeat the same smoke.
   No database rollback is involved.

## Measurement

Record a private 28-day baseline before release, restricted to Finland and web
search. Review generic material queries and local-store queries separately;
exclude OIKOS and Deco Paint spelling variants. Track impressions, clicks, CTR,
position and landing page, then compare equal periods after recrawl. Prefer
28/56-day trends; account for seasonality and do not claim causation from a single
before/after observation. Inspect `/`, `/contact/` and the plaster category after
publication before requesting recrawl. Prepared code is not an indexed change.

Paid Search is a separate optional step: inspect existing queries, budgets and
conversion measurement before proposing generic ad groups. This candidate does
not activate ads, increase budgets or assume a spending limit.

Google references:
[Search Essentials](https://developers.google.com/search/docs/essentials),
[title links](https://developers.google.com/search/docs/appearance/title-link),
[local ranking](https://support.google.com/business/answer/7091).

## Runtime reconciliation and approval — 15 December 2026

The owner approved publication in the follow-up chat. Chrome extension input
failed after update/restart; authenticated cPanel access and actual terminal
commands work through the built-in browser. The four runtime files were exported
privately with mode 0600 outside the webroot. No credentials or database export
is included. `scripts/build_nonbrand_release.py` verifies all four audited
SHA-256 inputs before producing an isolated candidate and the existing guarded
installer manifest. Do not copy the repository versions over the live runtime.

The projection retains deployed emalimaali/homeenestoaine metadata, current
hero image preloads and active-slide selection, existing translations, all
unrelated view functions, the POST handler, scripts and the showroom/contact-form
block byte for byte. New home and contact copy/metadata are explicitly localized
for FI/SV/EN. The unrelated showroom approval/release in PR #30 is not implicitly
merged by this SEO release.

Local projection, AST/POST/hero/script preservation checks, 30 SEO/showroom tests,
SEO and mobile static validators passed. Hosting verification and production
publication evidence will be recorded after the exact GitHub candidate runs.
