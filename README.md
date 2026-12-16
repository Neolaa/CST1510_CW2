# COVID-19 Data Insights App

The COVID-19 Data Insights App is a web application that allows users to explore, analyse and manage COVID-19 data through visualisations and data analysis tools. It is designed for users who want to understand COVID-19 trends through an accessible and user-friendly interface.

**Data:** The dataset is retrieved from from 'https://disease.sh/v3/covid-19/countries' and stored in a csv file, 'DATA/raw.csv'

## Run it

Clone the repository and install the required dependencies:

```bash
python -m pip install -r requirements.txt
python fetch_data.py        # get the data from the API
python load_data.py         # put it in the database
streamlit run main.py       # start the app
```

When running the app locally, to use the Ask AI page, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put your API key and the required email configuration in it (never upload that file).


## What is in it

| File | Job |
|---|---|
| `fetch_data.py` | gets the COVID-19 dataset from the API |
| `load_data.py` | copies it into the database |
| `Home.py`,`pages/` | the Streamlit app |
| `app_model/` | the code: database, users, data, login state, AI |
| `tests/` | automated tests for the application's functionality |
| `requirements.txt` | list of python packages required to run the application |
| `.streamlit/` | streamlit configuration and example secrets settings. |

## Running the tests

Run the tests from the main project folder:

```bash
python -m pytest
```

## Main features

- User registration with email verification.
- Secure login using password hashing.
- Account profile and password management.
- COVID-19 data searching and management.
- Interactive dashboard with charts, metrics and a global map.
- AI-powered question and answer functionality.
- Protected pages accessible to authenticated users.

## Deployment

The application is deployed using Streamlit Community Cloud.

**Live application:** https://covid-19-data-insights.streamlit.app/

**Link to GitHub repository:** https://github.com/Neolaa/CST1510_CW2.git 

