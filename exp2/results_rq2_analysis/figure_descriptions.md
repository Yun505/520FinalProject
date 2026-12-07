# Figure descriptions

## spearman_reuse.png

![spearman_reuse.png](spearman_reuse.png)

Each cell is the Spearman rank correlation (rho) between a description property (rows) and an outcome (columns). Red = positive, blue = negative, white = no association; * = still significant after Holm correction across all 30 correlations tested. Rho ranks the values, so it is not distorted by a few heavily copied or edited skills. These are simple pairwise correlations with no controls, and they show association, not cause. Reuse = how many repositories (left) or distinct owners (right) contain identical content. All 10,349 skills.

## spearman_maintenance.png

![spearman_maintenance.png](spearman_maintenance.png)

Each cell is the Spearman rank correlation (rho) between a description property (rows) and an outcome (columns). Red = positive, blue = negative, white = no association; * = still significant after Holm correction across all 30 correlations tested. Rho ranks the values, so it is not distorted by a few heavily copied or edited skills. These are simple pairwise correlations with no controls, and they show association, not cause. Maintenance = commits to the skill file, days from its first to latest commit, and average days between commits. Only skills with commit history are included (2,414); the average gap exists only for skills with 2+ commits, so its n is smaller.

## nb_reuse.png

![nb_reuse.png](nb_reuse.png)

Each point is the rate ratio from a negative binomial regression, a model for counts where a few values are very large. A rate ratio above 1 (right of the dashed line) means a higher expected count for each one-standard-deviation increase in the property (for the verb flag: skills with an action verb vs. without). Bars are 95% confidence intervals with standard errors clustered by repository owner; filled points have intervals that exclude 1. Blue rows are the description properties of interest. Red bars show the range of the estimate across 200 random half-samples drawn by owner: a bar that stays on one side of 1 means the direction held regardless of which owners were sampled. Gray rows are the CONTROLS held fixed in the same model: skill body size and repository stars, so the blue estimates are what remains after accounting for them. Outcomes are counted as extra copies (repositories or owners minus 1). All 10,349 skills.

## nb_maintenance.png

![nb_maintenance.png](nb_maintenance.png)

Each point is the rate ratio from a negative binomial regression, a model for counts where a few values are very large. A rate ratio above 1 (right of the dashed line) means a higher expected count for each one-standard-deviation increase in the property (for the verb flag: skills with an action verb vs. without). Bars are 95% confidence intervals with standard errors clustered by repository owner; filled points have intervals that exclude 1. Blue rows are the description properties of interest. Red bars show the range of the estimate across 200 random half-samples drawn by owner: a bar that stays on one side of 1 means the direction held regardless of which owners were sampled. Gray rows are the CONTROLS held fixed in the same model: skill body size, repository stars and skill age (newer skills have had less time to collect commits). The outcome is commits after the first. Only skills with commit history (2,414).

## length_quintiles.png

![length_quintiles.png](length_quintiles.png)

Skills are split into five equal groups by description length (Q1 = shortest, Q5 = longest). Left: the share of skills found under more than one owner. Right: mean commits after the first (skills with commit history only). These are raw group averages with no controls, so they show the overall pattern but not the effect of length once body size, stars and age are held fixed.
