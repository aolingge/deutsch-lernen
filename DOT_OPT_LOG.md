# Dot 优化记录

## 2026-12-24 · “我的学习”不再等待实时目录

- **修复**：页面加载后立即从本机读取目标、收藏和任务。目录返回较慢时只更新收藏名称，不覆盖正在编辑的目标；目录获取失败时仍能勾选任务或导出 JSON。访问统计失败不会再被误报为目录故障。
- **验证**：在本地 Worker 上复现旧版问题。新版通过 `cd web && npm run verify`（128 条资源、12 类、9 项单元测试、145 页构建）和 `web/e2e/public_site.py` 的浏览器流程，新增 3 个回归场景。发布前隐私与 Markdown 本地链接检查也通过。
- **下一轮建议**：验证两个浏览器标签页同时编辑任务时，是否会因列表顺序改变而误操作其他任务。

## 2026-12-25 — next verified improvements

- Previous dot-opt: `f4b2e74fa6ef4fac0c3d8241ba878b71a798b25d`.
- Changes: Prevent an outdated task row in one tab from editing or removing its neighbor after a second tab changes the plan. A still-identifiable task is located by its contents rather than by a stale index; an already-removed or ambiguous imported duplicate triggers refresh without a write. Repeating an explicit favorite removal no longer re-adds it, and refreshing the lists does not discard unsaved goal inputs. Two files, no dependencies or storage-format change.
- Verification in Dot cloud:
  - Reconfirmed branch head and PR #18: the open 492-file redesign replaces /my-study/ with a saved-resource directory; these defects are independently active on dot-opt. No changes were made to PR #18.
  - On the unmodified pinned checkout, web/npm run verify passed (128 resources, 12 categories; Astro 0 errors, 0 warnings, 1 pre-existing hint; 9/9 Node tests; 145 static pages); original Chromium E2E passed all 20 listed flows with no page errors; PowerShell tools/publication-check.ps1 passed privacy and 111 Markdown links/documents checks.
  - Baseline red checks in two real same-origin Chromium tabs with only synthetic tasks: after deleting ALPHA, ticking BETA marked GAMMA instead and erased the unsaved hours; removing BETA twice deleted GAMMA; cancelling the same favorite twice re-added it; stale removal of the second imported duplicate deleted its neighbor.
  - After the changes web/npm run verify passed with the same counts, Chromium E2E passed all 24 listed flows (zero page errors, two-tab regressions included), and original PowerShell publication/privacy checks passed on 111 Markdown files. git diff --check passed. Used a temporary loopback Wrangler Worker, a newly seeded local D1 and Chromium Headless Shell (major version 156); no remote DB, deployed site, CI, user data or third-party media was touched.
  - The guard addresses actions from stale rendered rows. It is not a transactional lock for truly simultaneous browser writes, and it does not migrate or reject legacy duplicate entries.
- Next: review the isolated commits and prioritize independently reproducible, genuinely useful improvements. No production service or paid model invoked.

## 2026-12-25 — Answerable DSH practice and publication checks

- WS-1: the source and nominalised sentences now retain the actors and claims. The plural case contrast is explicit, and the sample answers stay folded until requested.
- TP-1: a labelled fictitious table supplies the missing basis for the comparison. Learners can distinguish a rising course count from a falling share and check their figures after writing.
- The previous log now lists the Chromium major version instead of a numeric sequence that the existing privacy scan flags. The scanner and all workflows are unchanged.
- Checked source–answer alignment, GFM tables and answer reveals, and independently recalculated the three shares and percentage-point change. Reran web verification, browser flows and the repository publication check locally; no deployment or official exam grading.

## 2026-12-25 — B1 relative pronouns: choose the case inside the clause

- Corrected the rule in the original subordinate-clause notes: gender and number come from the antecedent; case depends on the pronoun's role inside the relative clause, including case governed by a preposition.
- Kept the original examples and added a bilingual three-blank self-check. All three main clauses use the same accusative antecedent, while the relative pronouns are nominative, accusative and dative. Answers and reasons stay folded until the learner opens them.
- Verified the exercise and its answer reveal in a local Markdown preview at phone and desktop widths. The full web check passed (128 resources, 12 categories, 9 tests, 145 built pages); the local browser suite passed all 24 flows on a temporary Worker and D1. The repository privacy and Markdown link checks passed. No deployment, external media or real learner data was involved.
