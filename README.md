# National League Expected Goals Model

This project trains an expected goal model for the National League, the highest level of hockey in Switzerland. It is entirely trained on data available on the public API at [www.nationalleague.ch](https://www.nationalleague.ch).

This project was developped using Python 3.14.4, pandas 3.0.6 and scikit-learn 1.9.1

## Installation

#### Clone the repository
```bash
git clone git@github.com:stevesavary/nl-xg-model.git
```

#### Create a virtual environment
```bash
cd nl-xg-model
python -m venv venv
venv\Scripts\activate (Windows) or source venv/bin/activate (Linux)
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

The API endpoint provides a JSON structures of the following format:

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
| `sit` | The game situation. The possible values are "PP", "PK" and "EQ". |
| `type` | The result of the shot. The possible values are "BLOCK", "MISS", "SOG", "POST" and "GOAL" |
| `posX` | The X coordinate from which the shot was taken. 0 represents the right board and 30 the left board (from the point of view of the attacking team) |
| `posY` | The Y coordinate from which the shot was taken. 0 represents the end board, the goal line is at Y=4 and the blue line at Y=24 |

There is no field for empty net situations. However, the `actions` field from the main JSON structure provides a list of goal scored, penalties and goalkeeper changes that can be used to retrieve this information. Its contains, among others, the following fields:

| Key | Value Description |
|---|---|
| `teamId` | The ID of the team that took the action |
| `time` | The game time at which the action happened (a string indicating the minutes and seconds, for example "1234" means 12 minutes and 34 seconds) |
| `action` | The action that took place. Possible values are "goal", "faul", "out" (a goalkeeper comes out) and "in" (a goalkeeper goes in) |

Unfortunately, there are no information regarding actions preceding the shot (such as cross ice pass), goalkeeper position, opponents position, shooter handedness or shot type.

### Preprocessing

The first step in preprocessing the data is to remove blocked shots from the dataset. Since there is no information on whether the coordinates indicate where the shot was taken or where it was blocked, it is impossible to guarantee data quality. The second step is to remove duplicates, as some shots appear twice in the dataset. For this purpose, a shot is considered a duplicate if it is taken in the same game and by the same team as another shot with matching `pid`, `sec`, `time`, `posX`, `posY` and `type`.

The following features are obtained by preprocessing the raw data:

#### Location Data

`distance`: The distance to the centre of the net from where the shot was taken.

`angle`: The angle to the centre of the net from where the shot was taken. 0 represents a shot taken from right in front of the net , PI/2 a shot taken from the goal line. Since the data do not contain any information (such as shooter handedness) that would make a shot taken from one side more likely to score than a shot taken from the other side, the absolute value of the angle is used, thus removing any distinction between shots taken from the left and from the right. This has the advantage of providing more data for every possible shooting position.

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

There feature are added to help the model learn links between game flow data and scoring probability. A shot is deemed to have been the result of a rebound if it happens within two seconds of a shot taken by the same team, while a shot from a counterattack is defined as a shot taken within eight seconds of a shot taken by the opposing team. 

#### Target

`is_goal`: Whether a shot results in a goal.

The target is obtained by checking whether the value in the `type` field is equal to "GOAL".

## Data Selection

## Feature Selection