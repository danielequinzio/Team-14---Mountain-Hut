RETROSPECTIVE (Team 14)
=====================================

The retrospective should include _at least_ the following
sections:

- [process measures](#process-measures)
- [quality measures](#quality-measures)
- [general assessment](#assessment)

## PROCESS MEASURES

### Macro statistics

- Number of stories committed vs done : 7 vs 7
- Total points committed vs done : 22 vs 22
- Nr of hours planned vs spent (as a team) : 80h 15m vs 81h 16m

**Remember**  a story is done ONLY if it fits the Definition of Done:

- Unit Tests passing
- Code review completed
- Code present on VCS
- End-to-End tests performed

> Please refine your DoD

### Detailed statistics

| Story                              | # Tasks | Points | Hours est. | Hours actual |
|------------------------------------|---------|--------|------------|--------------|
| _#0_                               | 25      |    -   | 36h 35m    | 37h 25m       |
|  #9                                | 9       | 5      | 10h        | 9h 55m       |
| #10                                | 13      | 5      | 10h 20m    | 10h 20m      |
| #11                                | 7       | 2      | 4h 35m     | 4h 25m       |
| #12                                | 2       | 3      | 1h         | 1h           |
| #20                                | 13      | 3      | 10h 15m    | 10h 26m      |
| #21                                | 7       | 2      | 4h         | 4h           |
| #22                                | 7       | 2      | 3h 30m     | 3h 45m       |

> MH-12 was already implemented in Sprint 1, because we did not notice it was a separate user story. In this sprint we only added two tasks: frontend testing and code review, to check that the requirements were met and covered by tests.

- Hours per task <span style="color:red">per person</span> (average, standard deviation): 
  
|        Member         |   Mean            |  StDev           |
|-----------------------|-------------------|------------------|
| Daniele Iacono        |    46m            | 41m              |
| Daniele Quinzio       |    49m            | 38m              |
| Alessandro Marinari   |    49m            | 42m              |
| Dogukan Postoglu      |    43m            | 39m              |
| Maximiliano Zurlo     |    48m            | 40m              |


- Total task estimation error ratio:
$$
\frac{\sum_i estimation_{task_i}}{\sum_i spent_{task_i}} - 1
 = -0.0125 \rightarrow -1.25\%
$$ 


## QUALITY MEASURES

- Unit Testing:
  - Total hours estimated: 5h 45m
  - Total hours spent: 5h 25m
  - Nr of automated unit test cases: 225 
  - Coverage (if available): 100% (backend)
- Integration testing:
  - Total hours estimated: 4h 45m
  - Total hours spent: 5h
- E2E testing:
  - Total hours estimated: 2h 45m
  - Total hours spent: 2h 55m
- Code review:
  - Total hours estimated: 4h 50m
  - Total hours spent: 4h 50m
- Technical Debt management:
  - Strategy adopted (summary): After the last sprint, SonarCloud showed two failed quality gates. First, we fixed the most important issues to pass them. Then we worked on older issues, starting from the most severe and, at the same severity, from the ones needing less effort.
  - Total hours estimated at sprint planning: 6h 40m
  - Total hours spent: 6h 45m



## ASSESSMENT

- What caused your errors in estimation (if any)?

  We made mistakes in assigning story points when we defined them. For instance, MH-20 (3 points) had almost the same estimated and spent hours as MH-09 and MH-10 (5 points each). Moreover, from detailed statistics section, we can look that MH-20 has the same number of tasks of MH-10 and we have more tasks for MH-20 rather than MH-09 which it has more story points. Also, for MH-10 we had to review our implementation and make some changes (reviewing create menus and adding edit and delete for menus). Moreover, we underestimated horizontal task because they required more effort by the team, especially to resolve technical debt, final overall testing and update technical documentation.

- What lessons did you learn (both positive and negative) in this sprint?

  - **Negative**: in sprint planning we need to define the tasks of each story better, to avoid under- or overestimating the work. 
  - **Positive**: team coordination is improving, even if there is still work to do. Adding an extra backend and frontend meeting was a good idea, because we expected some difficulties with some stories.

- Which improvement goals set in the previous retrospective were you able to achieve?

  - We improved our Git workflow, with better branches and merges requests.
  - We partly improved communication between backend and frontend developers, especially during meetings.
  - We improved to respect deadline that we set to complete the work.

- Which ones you were not able to achieve? Why?

  - Communication improved only partly: it is good in meetings, but not yet in the Telegram group, especially in the first week of the sprint.

- Improvement goals for the next sprint and how to achieve them (technical tasks, team coordination, etc.)

  - **Better daily communication**: share progress and problems in the group chat every day, especially in the first week.
  - **Better time split**: split our work more evenly across the two weeks of the sprint, so that nobody works mostly in the second week.
  - **Plan the stories better at the start**: decide in sprint planning how to develop  each story, to avoid changes during the sprint.
  

- One thing you are proud of as a Team!!

  We completed all the user stories of the sprint and quickly fixed the issues left from the last sprint.
