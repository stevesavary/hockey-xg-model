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
| `--preprocess` | Preprocess the raw into training data |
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



## Data Selection

## Feature Selection