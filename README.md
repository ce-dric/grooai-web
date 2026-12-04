# GrooAI — company website

Company and product site for GrooAI (그루에이아이), served by GitHub Pages at **https://grooai.dev**.

## Files

- `index.html` — home: services, reference architecture, use cases, engagements, about, contact
- `product.html` — platform and architecture in detail (capabilities, technology, security)
- `company.html` — company, founder, principles, contact details
- `terms.html` — Terms of Service (English, with a Korean summary)
- `privacy.html` — Privacy Policy (English, with a Korean summary)
- `site.css` — the shared stylesheet (no build step, no JavaScript)
- `sitemap.xml`, `robots.txt`
- `CNAME` — the custom domain GitHub Pages serves (`grooai.dev`)

## Local preview

Open `index.html` in a browser. Nothing to install.

## Deploying

Push to `main`. GitHub Pages publishes the repository root; `CNAME` and "Enforce HTTPS"
keep the custom domain on `https://grooai.dev`.

DNS (at the registrar, Name.com):

- `A` records on `@` → `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
- `CNAME` on `www` → `ce-dric.github.io`

## Content

Company details come from the business registration (사업자등록증명):
GrooAI (그루에이아이), representative Changwoo Song (송창우),
Business Reg. 104-47-04055, 361 Dosan-ro, Seo-gu, Daejeon 35264, Republic of Korea.
Contact: changwoo@grooai.dev (forwarded to changwoo.dev@gmail.com).

The site states only what the studio actually does — no customer counts, logos or
results are claimed. Update `lastmod` in `sitemap.xml` and the "Last updated" date on
`terms.html` / `privacy.html` when those texts change.
