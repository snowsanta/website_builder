**LEAD Fullstack: AI-Assisted Build**

Mini Site Builder

*Duration: 90 minutes  |  AI tools: encouraged*

# **Overview**

You will build a small but complete website builder in 90 minutes using AI coding tools (Cursor, Claude Code, or similar). The product has three parts: an admin builder where users compose pages from blocks, a backend that stores and serves page data, and a public site that renders published pages.

This is not a test of how much you can ship. It is a test of how you scope, design, and orchestrate AI to deliver a working end-to-end slice. We expect you to cut features deliberately. A working narrow slice beats a broken broad one every time.

## **What we are evaluating**

* **Scoping judgment** — do you cut the problem to fit the time, or try to build everything?

* **System design** — is your data model sane? Are concerns separated cleanly?

* **AI orchestration** — do you verify what AI generates, break work into pieces, catch hallucinations?

* **Code quality** — readable, sensibly structured, with deliberate decisions you can defend.

# **The Product**

A multi-page site builder. A user can create a site (optionally from a template), edit pages by adding and arranging content blocks, and publish the site so it becomes viewable on a public URL. The publish step is asynchronous — it goes through a processing pipeline before the site is live.

## **Component 1 — Admin Builder (\`/admin\`)**

* Site list view — see all sites the user has created, create new ones, delete existing ones.

* Create from template — when creating a new site, the user picks a starter template from a gallery.

* Template gallery with search — list of available templates, searchable by name and filterable by category and tags. The gallery should be usable: search must actually narrow results.

* Page editor — within a site, user can add/delete pages and edit a page's blocks.

* Block types — support at least: Heading, Text, Image, Button. A Divider block is a nice extra.

* Block operations — add a block (click a block in the palette), reorder via up/down buttons, edit block properties in a side panel, delete a block.

* Live preview — a preview pane that renders the page as the user is editing it.

* Publish — a “Publish Site” button kicks off an async job. The UI must show job status (queued → processing → published, or failed). Polling is fine; websockets are not required.

**Note:** Drag-and-drop reordering is a stretch goal. Click-to-add plus up/down arrows is fully sufficient. Do not start with drag-and-drop.

## **Component 2 — Public Site (\`/sites/:siteSlug\` and \`/sites/:siteSlug/:pageSlug\`)**

* Renders the published version of a site. Drafts are not visible here.

* Multi-page navigation works (links between pages within a site).

* Reads from the published snapshot, not the live editing data. The draft-vs-published separation is an explicit part of the design.

* No auth, no editing — read-only rendering.

## **Component 3 — Backend**

* Data model covering: sites, pages, blocks, templates, and publish jobs.

* Search endpoint — GET /api/templates accepting query, category, and tag filters. SQL LIKE, SQLite FTS5, or in-memory filtering are all acceptable. We do not expect Elasticsearch.

* Publish endpoint — POST /api/sites/:id/publish enqueues a job and returns a job ID. A worker processes the job (simulate work with a 3–5 second delay; copy draft → published snapshot; optionally validate blocks).

* Job status endpoint — GET /api/jobs/:id returns current status.

* **Queue implementation —** in-process is fine. A jobs table in your DB plus a setInterval worker, or a Promise-based queue, is the expected approach. You do not need Redis or BullMQ. If you choose to use real infrastructure, the setup time counts against you.

* **Storage —** SQLite (better-sqlite3 or similar) or a JSON file. Do not set up Postgres/Mongo Atlas. Setup time will kill you.

# **Templates: How They Work**

We provide seed-data/templates.yaml in the starter repo. It contains 8–10 starter templates with categories, tags, and block content.

**You design the storage schema.** The seed file's structure is illustrative, not prescriptive. The block shapes in the YAML are suggestions — feel free to transform them into whatever schema you choose to store. Decisions you should think about:

* How do you represent a block? Is size: large on a heading the same as level: 1, or different things?

* Are templates a separate table, or just pages with isTemplate: true? What happens when a user creates a site from one — clone the blocks, or reference the template?

* How are blocks ordered within a page? Array index, or explicit ordering field?

Write a seed script (npm run seed) that loads templates.yaml into your database in the shape you choose. Your search endpoint queries this data.

# **Recommended Stack**

You may use any stack, but we suggest the following because it minimizes setup time. A monorepo with admin and public site as separate routes in the same Next.js app is the fastest path.

* **Frontend:** Next.js or Vite \+ React, Tailwind for styling

* **Backend:** Next.js API routes, Express, or FastAPI

* **Storage:** SQLite (better-sqlite3) or a JSON file

* **Single repo,** single command to run (e.g. npm run dev)

**Avoid:** splitting admin, public, and backend into three separate services — CORS and port management will eat 20 minutes. Avoid heavyweight builder libraries (Craft.js, GrapesJS) — their docs alone will burn 30 minutes.

# **Suggested Time Budget**

| Time | Focus |
| :---- | :---- |
| 0–15 min | Read spec, sketch data model (sites/pages/blocks/templates/jobs), pick stack, scaffold |
| 15–45 min | Backend: data model, CRUD for sites/pages/blocks, seed templates, search endpoint, publish endpoint with queue \+ worker |
| 45–70 min | Admin frontend: site list, template picker with search, page editor with block CRUD, publish button with status polling |
| 70–85 min | Public site rendering from published snapshot |
| 85–90 min | Walkthrough prep, note what was cut and why |

# **Stretch Goals (only after core works)**

Do not start any of these until the core flow works end to end. We will weight a complete core slice far above a partial one with stretch goals attempted.

* Drag-and-drop reordering of blocks

* Undo/redo in the editor

* More block types (Divider, Video, Columns)

* Style controls per block (color, alignment)

* Real-time job status via websockets instead of polling

* Validation of blocks during publish (e.g. button without link → fail the job)

# **Constraints and Rules**

* **AI tools encouraged.** Cursor, Claude Code, GitHub Copilot, ChatGPT — all fair game. Use them well.

* **Save your AI conversation history.** We will review it. Export the chat or screenshot the key prompts. This is a major part of the evaluation.

* **Commit frequently.** Small, descriptive commits. We will look at your git history.

* **Keep a SCRATCH.md** in the repo with a running list of decisions and trade-offs you made. One-liners are fine.

* No external paid services. Everything must run locally.

* Use the provided seed data. Do not invent or expand the template list.

# **Deliverables**

1. Working code in a single repo, runnable with one command after \`npm install\` (or equivalent).

2. README with run instructions and a short list of what works, what does not, and what you intentionally cut.

3. SCRATCH.md (or similar) with key decisions and trade-offs.

4. Your AI chat history (export, screenshots, or copy-pasted log).

5. A 2–3 minute walkthrough at the end where you show the working flow end to end and explain your cuts.

# **Evaluation Rubric**

| Axis | Weight | What we look for |
| :---- | :---- | :---- |
| Working end-to-end slice | 35% | Create site → edit page → publish → see on public URL. The publish flow must be async with observable status. |
| Data model & system design | 30% | Block schema, site/page/block hierarchy, draft vs. published separation, job status modeling, search query design. |
| AI usage quality | 20% | Prompts broken into pieces, AI output verified, hallucinations caught. Not one giant prompt; not blindly pasted output. |
| Code quality & scope decisions | 15% | Readable code, sensible naming, deliberate cuts you can articulate. |

## **Questions to expect in the walkthrough**

* Walk us through your data model. Why did you shape it this way?

* How is a draft different from a published version in your design?

* What happens if a publish job fails halfway? How would you handle re-publishing?

* How would your search scale to 10,000 templates?

* Show us a moment where AI produced something wrong or incomplete and you caught it.

* What did you cut, and why?

# **Common Pitfalls (read this)**

* Building drag-and-drop first because it's the fun part. It is a stretch goal. Do it last or skip it.

* Spinning up Redis, Postgres, or Elasticsearch. Setup eats 20+ minutes for no signal gain.

* Splitting admin, public, and backend into three services. CORS and ports will burn time. Use one app.

* Skipping the draft/published split and just toggling an \`isPublished\` flag. Works, but loses points — be ready to defend it.

* Implementing the queue as setTimeout(publish, 3000\) with no real status tracking. Checking the box without understanding it.

* Not testing the publish → public-render flow until minute 85\. Test it at minute 50\.

* Pasting 400-line AI output without reading it, then debugging blind. Read what AI gives you.

# **Final Note**

We care more about the slice that works than the surface area you cover. Cut aggressively, integrate continuously, and explain your decisions. Good luck.
