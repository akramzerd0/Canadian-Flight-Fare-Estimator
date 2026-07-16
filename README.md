# Canadian-Flight-Fare-Estimator

# Canadian Flight Fare Estimator

A machine learning web application that estimates flight fares between major Canadian cities.

The application uses a Random Forest regression model trained on approximately 10,000 flight records. Users can select their departure city, destination, airline, travel date, number of stops, and flight schedule to receive an estimated fare and a realistic price range.

> This project is a portfolio demonstration. It does not use live airline inventory and does not guarantee current ticket prices.

---

## Live Demo

Try the application here:

[Open the Canadian Flight Fare Estimator](https://huggingface.co/spaces/zakram23/CanadianFlightFarePredictor)

---

## Application Preview

![Canadian Flight Fare Estimator](screenshots/appscreenshot.png)

---

## Project Overview

The goal of this project is to estimate Canadian flight fares using historical flight data and machine learning.

The complete workflow includes:

- Data collection and preparation
- Data cleaning and preprocessing
- Feature engineering
- Exploratory data analysis
- Model training and evaluation
- Model packaging
- Gradio web application development
- Deployment on Hugging Face Spaces

---

## Features

- Estimate fares between major Canadian cities
- Select airline and number of stops
- Enter departure and arrival times
- Automatically calculate flight duration
- Handle overnight flights
- Display an estimated fare
- Display a realistic expected price range
- Validate incorrect or missing inputs
- Provide an interactive Gradio interface

---

## Machine Learning Model

The application uses a **Random Forest Regressor**.

The model was trained using features such as:

- Airline
- Departure city
- Destination city
- Travel day
- Travel month
- Departure hour and minute
- Arrival hour and minute
- Flight duration
- Number of stops

Categorical and time-based variables were transformed into numerical features before training.

---

## Model Performance

The model achieved approximately:

| Metric | Result |
|---|---:|
| R² Score | 0.88 |
| Mean Absolute Error | $52.48 |
| Root Mean Squared Error | $106.01 |
| Mean Absolute Percentage Error | About 9.5% |

An R² score of approximately 0.88 means that the model explains around 88% of the variation in flight prices within the dataset.

The results should be interpreted as estimates based on the available training data.

---

## Technologies Used

- Python
- pandas
- NumPy
- scikit-learn
- Random Forest Regression
- Gradio
- Hugging Face Spaces
- Jupyter Notebook
- Pickle
- Git and GitHub

---

## 📁 Project Structure

```text
Canadian_Flight_Fare_Estimator/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── data/
│   ├── Data_Train.csv
│   └── Data_Test.csv
│
├── models/
│   └── model_bundle.pkl
│
├── notebooks/
│   └── train_and_export_model.ipynb
│
├── Scripts/
│   ├── build_dataset.py
│   ├── test_amadeus.py
│   └── test_api.py
│
└── screenshots/
    └── appscreenshot.png
