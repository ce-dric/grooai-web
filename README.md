# GrooAI — company and product website

Website of GrooAI (그루에이아이), a software product company in Daejeon, Republic of Korea,
served by GitHub Pages at **https://grooai.dev**.

The company builds and operates its own AI SaaS. The first product is
**「AI 민원교통정리」 (Minwon Helper)**, live at
`https://minwon-helper-five.vercel.app`.

## Files

- `index.html` — home: live product, how it works, business model, pricing, data handling, roadmap, about, contact
- `product.html` — the product in detail: problem, architecture (state machine + policy), features, plans, technology, roadmap
- `company.html` — company, founder, principles, milestones, contact details
- `terms.html` — Terms of Service for the SaaS (English, with a Korean summary)
- `privacy.html` — Privacy Policy for the product (English, with a Korean summary)
- `site.css` — the shared stylesheet (no build step, no JavaScript)
- `assets/minwon-helper-live.png` — screenshot of the live product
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

## Content rules

- Position: a product company that develops and operates proprietary AI software sold by
  subscription. No agency, consulting, workshop, training or "adapted to each client" language.
- Company details come from the business registration (사업자등록증명): GrooAI (그루에이아이),
  representative Changwoo Song (송창우), Business Reg. 104-47-04055,
  361 Dosan-ro, Seo-gu, Daejeon 35264, Republic of Korea. Contact: changwoo@grooai.dev.
- The residential unit number is never published — road-name address only.
- Claims stay checkable: the live product URL, the features it actually has, the stack it runs
  on. Roadmap items are labelled as plans, and pricing is labelled early access.
- Update `lastmod` in `sitemap.xml` and the "Last updated" date on `terms.html` /
  `privacy.html` when those texts change.
