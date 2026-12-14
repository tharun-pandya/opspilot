# OpsPilot project rules

OpsPilot is a small factory planning tool in Python 3.11.

Flow: scanned work order image -> OCR text -> order fields with confidence
-> predict machine minutes per step -> build a schedule with OR-Tools CP-SAT
-> check the schedule with separate code -> explain why a job is late.

## Code style

1. Plain Python. Functions and small dataclasses. No metaclasses, no deep inheritance, no clever one-liners, no heavy generics, no unneeded design patterns.
2. Functions under about 30 lines, one job each. Files under about 250 lines; split if larger.
3. Names are full simple English words (order_id, machine_free_at). Only i and j allowed as short names in tiny loops.
4. Comments are short plain English and explain WHY, only where the reason is not obvious. No banners, no emojis, no numbered "Step 1" comments, no mention of tools or authors.
5. One-line docstrings on public functions only.
6. Type hints on function signatures only.
7. Prefer the standard library. Add a package only when truly needed and add it to requirements.txt.
8. Errors: raise ValueError with a clear message. The API turns them into HTTP errors.
9. Use the logging module with simple messages. No print in library code.
10. Every random action takes a seed so results repeat.
11. No secrets in code. Read environment variables. Keep .env.example updated.
12. Never invent numbers. Any number in README or reports must come from code that was run.

## Frontend rules (folder: frontend/)

Stack: React 18 + Vite + plain JavaScript (JSX), Bootstrap 5 from npm, react-router-dom, one custom CSS file. Nothing else.
NOT allowed: TypeScript, axios, Redux, MUI or other UI libraries, chart libraries, CSS-in-JS, Tailwind, icon packs.

1. Function components and hooks only (useState, useEffect, useMemo, useContext, useRef). One component per file. Component files under about 150 lines; split if larger.
2. Names: PascalCase for components, camelCase for functions and variables, full simple English words.
3. All network calls live only in src/api/client.js. Components never call fetch directly.
4. Every screen that loads data must show three states: loading, error (friendly text), and empty (a short message).
5. Shared data (API config, theme) goes in a React context. Do not pass props through more than two levels.
6. Do not use useEffect to compute values that can be computed during render.
7. Lists use stable keys (ids, never array index when ids exist).
8. Layout and components use Bootstrap classes. Our own CSS goes in src/styles/app.css only: CSS variables (custom properties), flex/grid for the page parts Bootstrap does not cover, the Gantt chart styles, one media query for phones, dark mode through [data-bs-theme="dark"]. No inline style attributes, except SVG sizes and positions that must be calculated.
9. Accessibility: every input has a label; images have alt text; status is shown with TEXT as well as colour; buttons are real <button> elements; the Gantt has an aria-label summary.
10. Comments: short plain English, explain WHY only, no emojis, no banners, no mention of tools or authors. No commented-out code. No console.log.
11. ESLint must pass with no warnings. Vitest tests must pass.
12. Never type result numbers into the UI. Show only what the API returns.

## Working rules

- Do only what the current prompt asks. No extra features or files.
- After writing code, run the commands and tests the prompt lists, fix failures, and show the final output.
- Keep requirements.txt and pyproject.toml correct.
- Do not change code from earlier prompts unless a test proves a bug; say clearly what you changed.
