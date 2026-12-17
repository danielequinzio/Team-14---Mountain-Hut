RETROSPECTIVE (Team 14)
=====================================

The retrospective should include _at least_ the following
sections:

- [process measures](#process-measures)
- [quality measures](#quality-measures)
- [general assessment](#assessment)

## PROCESS MEASURES

### Macro statistics

- Number of stories committed vs done : 5 vs 5
- Total points committed vs done : 22 vs 22
- Nr of hours planned vs spent (as a team) : 80h 30m vs 80h 45m

**Remember**  a story is done ONLY if it fits the Definition of Done:

- Unit Tests passing
- Code review completed
- Code present on VCS
- End-to-End tests performed

> Please refine your DoD

### Detailed statistics

| Story                              | # Tasks | Points | Hours est. | Hours actual |
|------------------------------------|---------|--------|------------|--------------|
| _#0_                               | 19      |    -   | 36h        | 35h 50m      |
| #13                                | 19      | 8      | 18h        | 17h 55m      |
| #14                                | 4       | 3      | 3h         | 3h 25m       |
| #23                                | 10      | 3      | 7h         | 7h 10m       |
| #24                                | 11      | 5      | 10h        | 10h 35m      |
| #25                                | 8       | 3      | 6h 30m     | 5h 50m       |

- Hours per task <span style="color:red">per person</span> (average, standard deviation):

|        Member         |   Mean            |  StDev           |
|-----------------------|-------------------|------------------|
| Daniele Iacono        |    54m            | 39m              |
| Daniele Quinzio       |    56m            | 38m              |
| Alessandro Marinari   |    53m            | 41m              |
| Dogukan Postoglu      |    50m            | 37m              |
| Maximiliano Zurlo     |    48m            | 36m              |



- Total task estimation error ratio:

$$
\frac{\sum_i estimation_{task_i}}{\sum_i spent_{task_i}} - 1
 = -0.0031 \rightarrow -0.31\%
$$ 


## QUALITY MEASURES

- Unit Testing:
  - Total hours estimated: 7h
  - Total hours spent: 6h 50m
  - Nr of automated unit test cases: 361
  - Coverage (if available): 97% (backend)
- Integration testing:
  - Total hours estimated: 7h 15m
  - Total hours spent: 7h 30m
- E2E testing:
  - Total hours estimated: 2h 45m
  - Total hours spent: 2h 35m
- Code review:
  - Total hours estimated: 3h 30m
  - Total hours spent: 3h 20m
- Technical Debt management:
  - Strategy adopted (summary): We used a similar approach to the last sprint: we prioritized the most severe SonarCloud issues and, among those of equal severity, the ones that need the least effort. Among the open issues, the most severe ones were Medium, so we fixed 4 of the least demanding ones in the frontend (30 minutes spent on each) and left the more demanding issues.
  - Total hours estimated at sprint planning: 2h
  - Total hours spent: 2h


## ASSESSMENT

- What caused your errors in estimation (if any)?

  We made some mistakes in setting the story points during planning. For example, MH-14 (3 points) required just 3h 25m, whereas MH-23 and MH-25 (3 points as well) required 7h 10m and 5h 50m. In addition, looking at the detailed statistics table, MH-14 contains only 4 tasks, against 10 for MH-23 and 8 for MH-25. Also, the function that notifies a booking change (MH-290) took 85m instead of 60m, and for this reason MH-14 ended 25m over its estimate.

- What lessons did you learn (both positive and negative) in this sprint?

  - **Negative**: We still had a few tasks left with only a few days until the presentation, so we had to merge them on the final days, which put a bit more stress on the team.
  - **Positive**: Using separate branches for the backend and frontend, each with its own pull request into dev, kept code reviews smaller and made it clear who was responsible for what. We found this approach in the last sprint, and it made our work much easier and more organized in this one.

- Which improvement goals set in the previous retrospective were you able to achieve?

  - We improved the planning of the stories at the start: right after last Monday's presentation, we held the sprint planning the very next day and got off to a fast start.
  - We achieved a better time split between the two weeks overall: even though we had 3 fewer days to work than in the previous sprint and time was tight, we spread most of the tasks across the sprint and worked harder in the first days.

- Which ones you were not able to achieve? Why?

  - Better daily communication is still missing: we still tend to save the most detailed discussions for meetings, and our communication on Telegram hasn't reached the level we wanted yet.

- Improvement goals for a future project and how to achieve them (this was the last sprint)

  - Avoid leaving tasks for the last days: finish core tasks earlier so we have a safety margin in case bugs or unexpected issues come up.
  - Be more active on Telegram: post even small updates in the group chat so everyone stays in the loop without waiting for the next meeting.

- One thing you are proud of as a Team!!

  Even though we had fewer days and a tight deadline this time, we completed all the stories we committed to, which showed how much progress we made since the beginning and how much better we coordinate as a team.
