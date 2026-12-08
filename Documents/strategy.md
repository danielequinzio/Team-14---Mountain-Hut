# TD Strategy – Team 14 – Mountain Hut

This document describes how Team 14 manages the **Technical Debt (TD)** of the *Mountain Hut* project: how code quality checks are included in our sprint activities and how we pay back technical debt.

---

## 1. Tools

- **SonarCloud** (SonarQube Cloud), linked to the GitHub repository of the project *Team 14 – Mountain Hut*.
- **Automatic analysis** on every push to the `main` branch and on every Pull Request.
- **Quality Gate**: SonarCloud default (*Sonar way*), applied to **new code**.
- **YouTrack**: tracking of TD tasks and of the hours spent on them.

---

## 2. Code quality checks during the sprint

1. **Definition of Done**: a user story / task is considered done only if:
   - all tasks done about user story
   - all tests pass;
2. **Pull Requests**: before merging into `main`, the SonarCloud analysis of the PR is checked. If the Quality Gate fails, the PR is not merged until the issues are fixed (if it is possible fix them).
3. **Horizontal TD tasks**: during sprint planning we defined **horizontal tasks** (not tied to a specific user story) dedicated to fixing the issues that caused the **failed Quality Gates**. These tasks are tracked on YouTrack with an hour estimate included in the sprint budget (80h per team).
4. **Retrospective**: at the end of each sprint we check the SonarCloud status (Quality Gate, number of issues, TD ratio, coverage) and compare it with the previous sprint.

---

## 3. TD payback strategy

### 3.1 Priorities

1. **Issues from the last sprint (new code)**
   We start by fixing the issues introduced in the last sprint that caused the **Quality Gate to fail**. Goal: bring the Quality Gate back to *Passed*.
2. **Older issues (overall code)**
   Once the Quality Gate passes, we address the older open issues, choosing those with:
   - **higher priority** (severity: Blocker → High/Critical → Medium/Major → Low/Minor → Info);
   - **lower effort** (remediation estimate provided by SonarCloud).
   For issues with the same severity, those with lower effort are fixed first.
3. Low-severity issues with high effort are postponed and re-evaluated in the following sprints.

### 3.2 Internal organization

- **Each team member fixes their own issues**, i.e. those related to the code they wrote (SonarCloud automatic assignment based on the commit author).

### 3.3 Workflow

1. Select issues on SonarCloud according to the priorities in section 3.1.
2. Link them to the corresponding horizontal TD task on YouTrack (with issue link and hour estimate).
3. Fix them on a dedicated branch and open a Pull Request.
4. Check the SonarCloud analysis of the PR (Quality Gate passed, issue closed).
5. Merge into `main` and close the YouTrack task, logging the hours actually spent.

---
