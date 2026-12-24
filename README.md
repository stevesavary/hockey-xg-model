# Hockey Expected Goals Model

This project trains an expected goal model for the National League, the highest level of hockey in Switzerland. It is entirely trained on data available on the public API at [www.nationalleague.ch](https://www.nationalleague.ch). It estimates the probability of a shot resulting in a goal based on shot location, game situation and game flow. It is trained using historical data and implemented using scikit-learn's HistGradientBoostingClassifier.

The model is used by the data visualisation dashboard at [github.com/stevesavary/hockey-data-visualisation](https://github.com/stevesavary/hockey-data-visualisation).

This project was developed using Python 3.14.4, pandas 3.0.6 and scikit-learn 1.9.1

## Installation

#### Clone the repository
```bash
git clone git@github.com:stevesavary/hockey-xg-model.git
cd hockey-xg-model
```

#### Create a virtual environment
**Windows (PowerShell)**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

**Linux / macOS**
```bash
python -m venv venv
source venv/bin/activate
```

#### Install dependencies
```bash
python -m pip install -r requirements.txt
```

## Usage

The project uses a SQLite database to store raw and training data. This lets users retrain the model without downloading or preprocessing all game data.

#### Run
```bash
python src/main.py [OPTION]
```

#### Command Line Options

| Option | Description |
|---|---|
| `--api` | Download all game data from the public API |
| `--preprocess` | Preprocess the raw data into training data |
| `--train` | Trains the model |

#### Examples

```bash
python src/main.py --api --preprocess
```
Download all game data from the public API and preprocess them

```bash
python src/main.py --train
```
Train the model based on the data already available in the database

```bash
python src/main.py --preprocess
```
Preprocess the data based on the raw data available in the database, without training the model

Note that the data will be downloaded from the public API and/or preprocessed if they are not available in the database, regardless of command line options.

## Data and Preprocessing

### API

The public API at [www.nationalleague.ch](https://www.nationalleague.ch) provides shot data for every single game played from the 2018-19 season onward. Unfortunately, there is no endpoint to access an entire season worth of data, they have to be downloaded game by game from:

```
https://www.nationalleague.ch/api/games/{game-id}
```

Where `{game-id}` is a string of format `SSSS1105000XXX`, with `SSSS` representing the season and `XXX` the single game ID within the season. For example, 20231105000006 represents game 006 of the 2022-23 season.

### Raw Data

The API endpoint provides a JSON structure of the following format:

```json
{
    "overview": {
        "gameId": "SSSS1105000XXX",
        "homeTeamId": "AAAAAA",
        "awayTeamId": "BBBBBB",
        (...)
    }
    (...)
    "actions": [...],
    "shotsHome": [...],
    "shotsAway": [...]
}
```

Where `shotsHome` and `shotsAway` list the shots taken by the home and visiting team respectively. These are arrays containing every single individual shot while providing the following data:

| Key | Value Description |
|---|---|
| `pid` | The ID of the player taking the shot |
| `sec` | The period in which the shot was taken |
| `time` | The game time (in seconds) at which the shot was taken |
| `sit` | The game situation. The possible values are "PP", "PK" and "EQ" (from the point of view of the home team). |
| `type` | The result of the shot. The possible values are "BLOCK", "MISS", "SOG", "POST" and "GOAL" |
| `posX` | The X coordinate from which the shot was taken. 0 represents the right board and 30 the left board (from the point of view of the attacking team) |
| `posY` | The Y coordinate from which the shot was taken. 0 represents the end board, the goal line is at Y=4 and the blue line at Y=24 |

Note that the value in the `sit` field must be converted to reflect the situation from the point of view of the team taking the shot.

There is no field for empty net situations. However, the `actions` field from the main JSON structure provides a list of goal scored, penalties and goalkeeper changes that can be used to retrieve this information. It contains, among others, the following fields:

| Key | Value Description |
|---|---|
| `teamId` | The ID of the team that took the action |
| `time` | The game time at which the action happened (a string indicating the minutes and seconds, for example "1234" means 12 minutes and 34 seconds) |
| `action` | The action that took place. Possible values are "goal", "faul", "out" (a goalkeeper comes out) and "in" (a goalkeeper goes in) |

Unfortunately, there is no information regarding actions preceding the shot (such as cross ice pass), goalkeeper position, opponents position, shooter handedness or shot type.

### Preprocessing

The first step in preprocessing the data is to remove blocked shots from the dataset. Since there is no information on whether the coordinates indicate where the shot was taken or where it was blocked, it is impossible to guarantee data quality. The second step is to remove duplicates, as some shots appear twice in the dataset. For this purpose, a shot is considered a duplicate if it is taken in the same game and by the same team as another shot with matching `pid`, `sec`, `time`, `posX`, `posY` and `type`.

The following features are obtained by preprocessing the raw data:

#### Location Data

`distance`: The distance to the centre of the net from where the shot was taken.

`angle`: The angle to the centre of the net from where the shot was taken. 0 represents a shot taken from right in front of the net, PI/2 a shot taken from the goal line. Shots taken from behind the net have an angle above PI/2. Since the data do not contain any information (such as shooter handedness) that would make a shot taken from one side more likely to score than a shot taken from the other side, the absolute value of the angle is used, thus removing any distinction between shots taken from the left and from the right. This has the advantage of providing more data for every possible shooting position.

Both are obtained from the `posX` and `posY` fields. Note that the centre of the net is located at X=15 and Y=4.

#### Situation Data

`is_pp`: Whether a shot was taken on the power play.

`is_sh`: Whether a shot was taken while shorthanded.

`is_en`: Whether a shot was taken against an empty net.

`is_pp` and `is_sh` are obtained from one hot encoding the `sit` field. `is_en` is obtained from the goalkeeper change information from the `actions` field.

#### Game Flow Data

`time_since_last_shot_capped`: How many seconds after the previous shot a given shot happens. Capped at 20s.

`is_same_team`: Whether the previous shot was taken by the same team.

These should help the model capture situations of high pressure where shots could be more dangerous. `time_since_last_shot_capped` is capped at 20 seconds as there is no information to gain from the time of the previous shot past a certain threshold.

#### Inferred Data

`is_rebound`: Whether a shot comes off a rebound.

`is_rush`: Whether a shot comes from a counterattack.

There feature are added to help the model learn links between game flow data and scoring probability. A shot is deemed to have been the result of a rebound if it happens within three seconds of a shot taken by the same team, while a shot from a counterattack is defined as a shot taken within eight seconds of a shot taken by the opposing team. 

#### Target

`is_goal`: Whether a shot results in a goal.

The target is obtained by checking whether the value in the `type` field is equal to "GOAL".

## Model Evaluation

Three key metrics were used to evaluate the model: log loss, Brier score and ROC-AUC. Furthermore, the predicted amount of goals scored was compared to the actual amount, split in bins for calibration.

Both log loss and Brier score evaluate how close the probabilities are to the actual outcome. While log loss heavily penalises confident predictions that turn out to be incorrect, Brier score is based on the squared error and measures the average error. ROC-AUC indicates how well the model can rank shots according to their probability of resulting in a goal. Calibration reflects how well the predicted probability matches the observed frequency of goals scored.

### Benchmark

The league itself uses its own expected goals model, with its prediction for each individual shot available in the game data discussed in the "Raw Data" section, starting with the 2022-23 season. It can thus be used as a benchmark for the model developed in this project.

#### Evaluation of the League's Own Expected Goals Model

| Season | Log Loss | Brier Score | ROC-AUC | Actual Goals Scored | Predicted Goals Scored | Goal Ratio |
| --- | --- | --- | --- | --- | --- | --- |
| 2022-23 | 0.3988 | 0.06131 | 0.7252 | 2,064 | 1,920 | 0.9302 |
| 2023-24 | 0.2150 | 0.05751 | 0.7625 | 2,011 | 2,106 | 1.0472 |
| 2024-25 | 0.2365 | 0.06148 | 0.7013 | 1,997 | 1,637 | 0.8197 |
| 2025-26 | 0.2404 | 0.06300 | 0.7024 | 1,955 | 1,611 | 0.8240 |

The data suggest that the model performs particularly well on the 2023-24 season, but has deteriorated considerably since.

## Model Selection

Most modern expected goal models use a gradient boosting classification tree such as sklearn's ```HistGradientBoostingClassifier```. However, it is still interesting to consider how it performs against other classification algorithms such as logistic regression or random forest.

These three algorithms were trained with a set of default hyperparameters on three different three season windows and applied to the following season. The following table shows the mean scores for all three training and test season combinations for each algorithm.

| Algorithm | Log Loss | Brier Score | ROC-AUC | Actual Goals Scored | Predicted Goals Scored | Goal Ratio |
| --- | --- | --- | --- | --- | --- | --- |
| Logistic Regression | 0.2215 | 0.05900 | 0.7486 | 1988 | 2016 | 1.014 |
| Random Forest | 0.2199 | 0.05876 | 0.7505 | 1988 | 2054 | 1.033 |
| Gradient Boosting | 0.2185 | 0.05862 | 0.7556 | 1988 | 2049 | 1.031 |

Gradient boosting outperforms the other algorithms across all three evaluation metrics and all three test seasons. Although the differences are relatively small, the consistency of the results makes it a reasonable choice for the final model. Moreover, the results are already better than the league's own model.

Still, a more thorough investigation would be required to establish whether these results are statistically significant. It should also be noted that all tests were done with a default set of hyperparameters without any tuning.

## Data Selection

This model was developed while the 2026-27 was underway, with the end goal of applying it to the 2026-27 season. Consequently, it was trained and tested on seasons between 2018-19 (the earliest season with data available on the public API) and 2025-26. In this section, each of these seasons will be referred to by the year in which they ended (i.e. 2026 refers to the 2025-26 season). 

Since hockey is not a stationary environment, with playing style and other trends influencing the distribution of shot characteristics evolving over time, the model should not be trained on future seasons so that information that was not available during the test season is not introduced. Furthermore, more recent seasons may better represent the current characteristics of the game. This makes it necessary to test different training windows to select the most appropriate training data for maximum performance.

In this section, different combinations of training and testing seasons are compared with the evaluation methods discussed earlier.

### Characteristics by Season

A quick inspection of the data reveals the following characteristics:

| Season | Total Shots | Total Goals | Shooting Pct | Power Play Shots Pct | Shorthanded Shots Pct | Empty Net Shots Pct | Rebound Shots Pct | Rush Shots Pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2019 | 25371 | 518 | 2.04 | 18.18 | 2.47 | 0.53 | 5.83 | 1.92 |
| 2020 | 25378 | 601 | 2.37 | 17.16 | 2.36 | 0.45 | 4.91 | 1.84 |
| 2021 | 26378 | 1822 | 6.91 | 19.46 | 3.10 | 0.64 | 8.48 | 1.49 |
| 2022 | 28172 | 1913 | 6.79 | 17.23 | 2.86 | 0.65 | 7.14 | 1.68 |
| 2023 | 29426 | 2064 | 7.01 | 17.41 | 2.50 | 0.83 | 7.19 | 1.57 |
| 2024 | 30231 | 2011 | 6.65 | 15.82 | 2.44 | 0.85 | 7.3 | 1.45 |
| 2025 | 29592 | 1997 | 6.75 | 15.44 | 2.04 | 0.76 | 7.64 | 1.43 |
| 2026 | 28283 | 1955 | 6.91 | 15.18 | 2.05 | 0.87 | 6.31 | 1.27 |

There is obviously an issue with the amount of goals recorded during the 2019 and 2020 seasons. This was confirmed by comparing the recorded goals against both the final scores of individual games and the league standings. It is thus reasonable to exclude the 2019 and 2020 seasons from the data used to train the model. Otherwise, the proportion of shots taken in the different game situations is fairly consistent and suggests that there was no change in the way data are recorded.

### Test Results

#### All Tests

| Training Seasons | Test Season | Log Loss | Brier Score | ROC-AUC | Actual Goals Scored | Predicted Goals Scored | Goal Ratio |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2021, 22 | 2023 | 0.2277 | 0.06145 | 0.7432 | 2064 | 2254 | 1.092 |
| 2022, 23 | 2024 | 0.2173 | 0.05801 | 0.7505 | 2011 | 2232 | 1.110 |
| 2023, 24 | 2025 | 0.2188 | 0.05856 | 0.7523 | 1997 | 1968 | 0.985 |
| 2024, 25 | 2026 | 0.2202 | 0.05951 | 0.7617 | 1955 | 1839 | 0.941 |
| | | | | | | | |
| 2021, 22, 23 | 2024 | 0.2170 | 0.05789 | 0.7514 | 2011 | 2249 | 1.118 |
| 2022, 23, 24 | 2025 | 0.2187 | 0.05852 | 0.7526 | 1997 | 2046 | 1.025 |
| 2023, 24, 25 | 2026 | 0.2199 | 0.05946 | 0.7628 | 1955 | 1851 | 0.947 |
| | | | | | | | |
| 2021, 22, 23, 24 | 2025 | 0.2185 | 0.05847 | 0.7527 | 1997 | 2069 | 1.036 |
| 2022, 23, 24, 25 | 2026 | 0.2198 | 0.05943 | 0.7622 | 1955 | 1905 | 0.974 |
| | | | | | | | |
| 2021, 22, 23, 24, 25 | 2026 | 0.2199 | 0.05944 | 0.7618 | 1955 | 1926 | 0.985 |

#### Summary

| Size of Training Dataset | Mean Log Loss | Mean Brier Score | Mean ROC-AUC | Goal Ratio |
| --- | --- | --- | --- | --- |
| 2 seasons | 0.2210 | 0.05938 | 0.7519 | 1.033 |
| 3 seasons | 0.2185 | 0.05862 | 0.7556 | 1.031 |
| 4 seasons | 0.2192 | 0.05895 | 0.7575 | 1.006 |
| 5 seasons | 0.2199 | 0.05944 | 0.7618 | 0.985 |

The experiments suggest that the model performs better when trained over 3 or 4 seasons, except for ROC-AUC, which increases with the size of the training dataset. A four season training window performs notably better at predicting the number of goals scored, despite a slightly worse log loss and Brier score than a three season one. This impression can be confirmed by looking at calibration.

#### Calibration

Training on 2021, 22, 23 and 24, Testing on 2025
| Bin | Actual Goal Rate | Predicted xG | Shots | Pred. xG 95% Confidence Interval |
| --- | --- | --- | --- | --- |
| (0.0, 0.05] | 0.0222 | 0.0217 | 14968 | 0.00233 |
| (0.05, 0.1] | 0.0722 | 0.0773 | 5829 | 0.00686 |
| (0.1, 0.2]  | 0.1277 | 0.1348 | 8272 | 0.00736 |
| (0.2, 0.4]  | 0.2546 | 0.2516 | 381 | 0.0436 |
| (0.4, 0.7]  | 0.5981** | 0.5057 | 107 | 0.0947 |
| (0.7, 1.0]  | 0.7714 | 0.8116 | 35 | 0.130 |

Training on 2022, 23, 24 and 25, Testing on 2026
| Bin | Actual Goal Rate | Predicted xG | Shots | Pred. xG Confidence Interval |
| --- | --- | --- | --- | --- |
| (0.0, 0.05] | 0.0212 | 0.0216 | 14731 | 0.00235 |
| (0.05, 0.1] | 0.0780 | 0.0760 | 5937 | 0.00674 |
| (0.1, 0.2]  | 0.1407 | 0.1355 | 7109 | 0.00796 |
| (0.2, 0.4]  | 0.2597 | 0.2507 | 362 | 0.0446 |
| (0.4, 0.7]  | 0.4955 | 0.5082 | 111 | 0.0930 |
| **(0.7, 1.0]**  | **0.9394** | **0.7886** | **33** | **0.139** |

The model shows good performance across the board, particularly for the top three bins, which include around 98% of the shots taken in either test season. Across the two experiments, only one bin (marked in bold) shows an actual goal rate falling outside of the 95% confidence interval of the predicted xG. This can be explained by the fact that all 33 shots were taken against an empty net. Since the data offer no information about pressure on the shooter, arguably the most important factor to evaluate the likelihood to score when there is no goalkeeper, it would be difficult to improve the model for this particular situation.

In the end, a four season training window was retained.

## Feature Selection

All tests so far have been done on the full set of features. However, it is important to make sure they all add predictive value to the model. In this section, the features described in the preprocessing section are split in four sets:

| Feature Set | Features Included |
|---|---|
| Location | position, angle |
| Game Situation | is_pp, is_sh, is_en |
| Game Flow | time_since_last_shot_capped, is_same_team |
| Inferred | is_rebound, is_rush |

The feature sets were then progressively added to the model and its performance evaluated for each combination.

#### Test Results

| Training Seasons | Test Season | Features | Log Loss | Brier Score | ROC-AUC | Actual Goals Scored | Predicted Goals Scored | Goal Ratio |
|---|---|---|---|---|---|---|---|---|
| 2021, 22, 23, 24 | 2025 | Location | 0.2279 | 0.06048 | 0.7171 | 1997 | 2081 | 1.042 |
| 2021, 22, 23, 24 | 2025 | Location, Game Situation | 0.2191 | 0.05864 | 0.7492 | 1997 | 2067 | 1.035 |
| 2021, 22, 23, 24 | 2025 | Location, Game Situation, Game Flow | 0.2186 | 0.05851 | 0.7526 | 1997 | 2069 | 1.036 |
| 2021, 22, 23, 24 | 2025 | Location, Game Situation, Game Flow, Inferred | 0.2185 | 0.05847 | 0.7527 | 1997 | 2069 | 1.036 |
||||||||||
| 2022, 23, 24, 25 | 2026 | Location | 0.2279 | 0.06128 | 0.7346 | 1955 | 1909 | 0.976 |
| 2022, 23, 24, 25 | 2026 | Location, Game Situation | 0.2229 | 0.05955 | 0.7605 | 1955 | 1907 | 0.975 |
| 2022, 23, 24, 25 | 2026 | Location, Game Situation, Game Flow | 0.2198 | 0.05944 | 0.7619 | 1955 | 1905 | 0.974 |
| 2022, 23, 24, 25 | 2026 | Location, Game Situation, Game Flow, Inferred | 0.2198 | 0.05943 | 0.7622 | 1955 | 1905 | 0.974 |

The test results show that there is a major improvement when the game situation features are added to the shot location features, while adding the game flow features provides a much smaller, though still noticeable improvement. The inferred features still seem to improve the model, but to a much smaller extent. Calibration is remarkably consistent through all sets of features. Another thing to notice is that the results are very similar between the two test seasons.

Since all sets of features have a positive impact on the model's predictive power, it makes sense to keep them in the final version.

## Hyperparameter Tuning

So far, all tests were done using a combination of hyperparameters that consists of reasonable, but arbitrarily set values.

```python
xg_model = HistGradientBoostingClassifier(
    loss='log_loss',
    max_iter=300,
    max_depth=4,
    min_samples_leaf=100,
    learning_rate=0.02,
    random_state=42,
    early_stopping=False
)
```

The following combinations were then tried using sklearn's ```RandomizedSearchCV``` class:

```python
param_distribution = {
    "learning_rate": [0.01, 0.015, 0.02, 0.03, 0.05],
    "max_iter": [200, 300, 400, 500, 600],
    "max_leaf_nodes": [7, 9, 15, 20, 31],
    "max_depth": [3, 4, 5, 6, None],
    "min_samples_leaf": [50, 75, 100, 125, 150],
    "l2_regularization": [0, 0.1, 0.5, 1, 2, 5, 10],
    "max_bins": [128, 180, 200, 255],
    "max_features": [0.7, 0.8, 0.9, 1.0]
}
```

The dataset consisted of all data from the 2022, 2023, 2024 and 2025 seasons, trying 75 parameter combinations with 5-fold cross validation. The 2026 season was set aside as a test dataset. The search gave the following results:

```
Best parameters:
{'min_samples_leaf': 125, 'max_leaf_nodes': 7, 'max_iter': 500, 'max_features': 0.8, 'max_depth': 3, 'max_bins': 200, 'learning_rate': 0.02, 'l2_regularization': 1}
Best CV log loss:
0.21913
```

Further fine tuning was then done using the ```GridSearchCV``` class. The following options were considered:

```python
param_distribution = {
    "min_samples_leaf": [100, 125, 150],
    "max_leaf_nodes": [5, 7, 9],
    "max_iter": [400, 500, 600],
    "max_depth": [3, 4],
    "l2_regularization": [0.5, 1, 2],
}
```

Using the same dataset, still with 5-fold cross validation, resulted in:

```
Best parameters:
{'l2_regularization': 2, 'max_depth': 3, 'max_iter': 600, 'max_leaf_nodes': 7, 'min_samples_leaf': 125}
Best CV log loss:
0.21909
```

This model was then tested on data from the 2026 season to compare it to the one using default hyperparameters.

| Hyperparameters | Log Loss | Brier Score | ROC-AUC | Actual Goals Scored | Predicted Goals Scored | Goal Ratio |
|---|---|---|---|---|---|---|
| Default Set | 0.2198 | 0.05943 | 0.7622 | 1955 | 1905 | 0.974 |
| Grid Search Result | 0.2199 | 0.05950 | 0.7622 | 1955 | 1902 | 0.973 |

This suggests that the default set of hyperparameters is extremely close to the optimal one. Since there is no statistically significant improvement, the final version will keep the default hyperparameters.

## Test Against 2026-27 Season

As of 23 December 2026, more than halfway through the 2026-27 season, the model, benchmarked against the league's own model, performs as follows:

| | Training Seasons | Test Season | Log Loss | Brier Score | ROC-AUC | Actual Goals Scored | Predicted Goals Scored | Goal Ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Model | 2023, 24, 25, 26 | 2027 | 0.2397 | 0.06517 | 0.7372 | 1322 | 1210 | 0.9153 |
| Benchmark | Not Publicly Disclosed | 2027 | 0.2500 | 0.06717 | 0.7175 | 1322 | 1261 | 0.9536 |

The model outperforms the benchmark on all of log loss, Brier score and ROC-AUC, but scores slightly worse on the overall calibration. The model also performs worse than on the 2025 and 2026 seasons.

## Potential Improvements

As data are obtained from a public API, getting more information about game events is outside of our control. The only new information that could be derived from the available data is the handedness of the player taking a shot. However, it is not directly provided and it would be necessary to individually fill it for every player, which would represent a considerable amount of work, but is certainly doable. Whether such an addition is desirable is, however, debatable. If the objective of the model is to evaluate a player's scoring skills, his handedness definitely plays a part in evaluating the quality of his scoring chances. On the other hand, if the model is used to evaluate how good a team is at creating scoring opportunities, it should not favour or penalise shots because of the characteristics of the players taking them.

Another option to improve the model is to derive more features from the available data. Some options worthy of exploring are listed below.

- Is a shot from the slot? A boolean value could easily be derived from the shot's coordinates to give more weight to shots from the most dangerous areas.
- How many shots did the team take in the last 30 seconds? This could help the model recognise periods of sustained pressure.
- Is the game in overtime? Overtimes are played 3 on 3 instead of 5 on 5, which is likely to have an impact on the quality of scoring chances.
- Did the shot result from a cross ice play? Checking whether the previous event happened within 2 seconds and on the other side of the ice could help the model identify shots where the goalkeeper is likely to be out of position.

Current features could also be improved. The definition of rebounds (shots taken within 3 seconds of a shot by the same team) and counterattacks (shots taken within 8 seconds of a shot taken by the other team) were chosen arbitrarily and could potentially be improved through more thorough research. The type of the previous shot could also be taken into account to decide whether a shot is a rebound, as rebounds come from saves or shots on the post rather than from shots missing the net.

Finally, the incidence of features on scoring probability should be more thoroughly investigated. The percentage of shots resulting in goals for a certain feature should be systematically compared to that of the entire dataset to get better information on their predictive value.