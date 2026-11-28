# Literature Review Guide

## Proposed review question

How can a scheduling algorithm select feasible recurring meeting times for student study groups while balancing group convenience, individual fairness and repeated inconvenience?

## Recommended structure

### 1. Availability polling and group scheduling

Explain the conventional availability-matrix approach used by scheduling polls. Discuss the limitation of binary availability: it reveals overlap but does not fully represent convenience, fairness or recurring burden.

### 2. Constraint-based meeting scheduling

Review work that represents unavailability as a hard constraint and preferences as soft constraints. Explain why this formulation fits student schedules containing classes, employment, commuting and caregiving responsibilities.

### 3. Schedule-aware student team formation

Review student-group research that uses common availability in group assignment. Keep this distinct from the proposed task: those models primarily decide who belongs in each group, while studEbudE initially selects a meeting time for a group that already exists.

### 4. Efficiency and fairness objectives

Compare maximum total utility with maximin or minimum-outcome objectives. Explain how maximizing an average can conceal one badly disadvantaged student. Introduce the proposed lexicographic ranking.

### 5. Repeated scheduling and student-specific gaps

Identify the gap: ordinary polls focus on one event, while study groups meet repeatedly. A scheduler should therefore track whether the same student is repeatedly assigned the least convenient time.

## Evidence matrix

| Source | Setting | Method | Main contribution | Relevance | Limitation for this project |
| --- | --- | --- | --- | --- | --- |
| Sycara and Liu 1994 | General meeting scheduling | Distributed constraints and negotiation | Separates constraints and preferences; relaxes constraints when no global solution exists | Foundation for hard and soft scheduling inputs | Not student-specific and predates modern polling interfaces |
| Brzozowski et al. 2006 | College-student group scheduling | Preference-based prototype | Goes beyond binary availability and evaluates user satisfaction | Direct precedent for preference-aware student scheduling | Does not address semester-long burden accumulation |
| Reinecke et al. 2013 | More than 1.5 million Doodle polls | Large-scale behavioral analysis | Shows that scheduling responses reflect social and cultural dynamics | Supports private response collection and caution about treating responses as neutral | Observational and not an optimization study |
| Roeder and Saltzman 2014 | University student teams | Constraint programming | Compares objectives based on common meeting opportunities | Direct evidence that average-only objectives can produce poor worst-case groups | Primarily forms groups rather than selecting a fixed group's meeting time |
| Bowers et al. 2022 | University student teams | Mixed-integer optimization | Guarantees a minimum number of common time slots while considering team criteria | Supports exact schedule-aware student optimization | Joint team formation problem is broader than the proposed MVP |
| Patro et al. 2022 | Virtual conference scheduling | Joint welfare and fairness optimization | Demonstrates conflict between aggregate efficiency and individual fairness | Supports reporting both mean and minimum utility | Conference scheduling differs from small recurring study groups |

## Core gap statement

Existing scheduling polls make overlapping availability visible, and optimization studies show how schedule compatibility can support student-team formation. Less attention has been given to automatically selecting equitable recurring meeting times after a student group has already been formed. The proposed scheduler addresses this narrower problem by separating hard availability from preference, protecting the least-satisfied student, and tracking cumulative inconvenience across repeated meetings.

## Claims to avoid

- Do not claim the algorithm is better before defining metrics and comparing baselines.
- Do not describe preference scores as objective measures of hardship.
- Do not claim that a selected time will improve learning outcomes without a separate educational evaluation.
- Do not claim novelty for intersecting availability alone.

## Suggested database searches

- `meeting scheduling constraint satisfaction preferences fairness`
- `student group formation common schedule optimization`
- `preference based group scheduling college students`
- `repeated fair scheduling cumulative burden`
- `online scheduling polls strategic voting social influence`

Search ACM Digital Library, INFORMS PubsOnline, IEEE Xplore, Scopus and Google Scholar. Use backward citation searching from Roeder and Saltzman and forward citation searching for newer student-team optimization studies.

## Starter references

Brzozowski, M. J., Carattini, K., Klemmer, S. R., Mihelich, P., Hu, J., and Ng, A. Y. (2006). groupTime: Preference based group scheduling. Proceedings of CHI 2006. https://doi.org/10.1145/1124772.1124929

Bowers, A., Bowers, M. R., Bryan, N., Letizia, P., and Murphy, S. (2022). Forming student teams to incorporate soft skills and commonality of schedule. INFORMS Journal on Applied Analytics, 53(2), 111-127. https://doi.org/10.1287/inte.2022.1129

Patro, G. K., Jana, P., Chakraborty, A., Gummadi, K. P., and Ganguly, N. (2022). Scheduling virtual conferences fairly: Achieving equitable participant and speaker satisfaction. Proceedings of The Web Conference 2022. https://doi.org/10.1145/3485447.3512136

Reinecke, K., Nguyen, M. K., Bernstein, A., Naf, M., and Gajos, K. Z. (2013). Doodle around the world: Online scheduling behavior reflects cultural differences in time perception and group decision-making. Proceedings of CSCW 2013, 45-54. https://doi.org/10.1145/2441776.2441784

Roeder, T. M., and Saltzman, R. M. (2014). Schedule-based group assignment using constraint programming. INFORMS Transactions on Education, 14(2), 63-72. https://doi.org/10.1287/ited.2013.0116

Sycara, K., and Liu, J. S. (1994). Distributed meeting scheduling. Proceedings of the 16th Annual Conference of the Cognitive Science Society.
