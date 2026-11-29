import pandas as pd
import math
from services import stocks_data
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.metrics import accuracy_score, mean_absolute_error
from sklearn.ensemble import RandomForestClassifier
from services.user_context import CANDIDATES


# these are the features we give the model to train on
FEATURES = ["daily_return", "five_day_return",
            "moving_average_ratio", "ten_day_rolling_std", "sixty_day_rolling_std"]
# minimum amount that our model needs to be better than to say we did better than guessing
MINIMUM_EDGE = 0.05

# takes the list of closing prices for the stock and creates a dataframe for us to work on


def build_features(closes):
    df = pd.DataFrame({"close": closes})
    df["daily_return"] = df["close"].pct_change()
    df["five_day_return"] = df["close"].pct_change(5)
    df["moving_average"] = df["close"].rolling(20).mean()
    df["moving_average_ratio"] = (df["close"] / df["moving_average"]) - 1
    df["ten_day_rolling_std"] = df["daily_return"].rolling(10).std()
    df["sixty_day_rolling_std"] = df["daily_return"].rolling(60).std()
    df = df.drop(columns=["moving_average"])
    return df

# take the dataset and add the target column which in this case is to predict a stock's volatility


def add_volatility_target(df):
    df = df.copy()
    df["future_volatility"] = df["daily_return"].rolling(5).std().shift(-5)
    df = df.dropna()
    df["target"] = (df["future_volatility"] >
                    df["sixty_day_rolling_std"]).astype(int)
    df = df.drop(columns="future_volatility")
    return df

# take the dataset and add the target column for actually predicting a stock's price


def add_return_target(df):
    df = df.copy()
    df["future_five_day_return"] = df["five_day_return"].shift(-5)
    df = df.dropna()
    df["target"] = df["future_five_day_return"]
    df = df.drop(columns="future_five_day_return")
    return df

# takes the dataset and the model type, separates the dataset into training/testing data (80/20), scales
# and scales the data. Train the model using model.fit and then make a prediction using the testing data
# and compare it to the actual answer to get the accuracy. The baseline is a percentage of if we were just
# randomly guess the answer.


def train_and_evaluate(df, model, verbose=True):
    X = df[FEATURES]
    y = df["target"]
    split = int(len(df) * 0.8)
    X_train = X.iloc[:split]
    X_test = X.iloc[split:]
    y_train = y.iloc[:split]
    y_test = y.iloc[split:]

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    model.fit(X_train_scaled, y_train)
    y_prediction = model.predict(X_test_scaled)
    accuracy = accuracy_score(y_test, y_prediction)
    baseline = max(y_test.mean(), 1 - y_test.mean())

    if verbose:
        print(f"\n--- {type(model).__name__} ---")
        print(f"Model accuracy: {accuracy:.1%}")
        print(f"Baseline: {baseline:.1%}")
        print("Predicted 1-rate:", y_prediction.mean())

    return model, scaler, accuracy, baseline


def run_regression(name, model):
    wins = 0
    improvements = []
    coverages = []
    print(f"\n=== {name} ===")
    for ticker, _ in CANDIDATES:
        history = stocks_data.get_history(ticker, period="5y")
        if history is None:
            print(f"{ticker}: Skipped -- No Data")
            continue
        df = add_return_target(build_features(history["closes"]))
        model, scaler, model_error, baseline_error = evaluate_regression(
            df, model, verbose=False)

        # R3: did the model beat "no change"?
        improvement = baseline_error - model_error
        improvements.append(improvement)
        if improvement > 0:
            wins += 1

        # R4: how often did the real 5-day return land inside predicted ± expected move?
        split = int(len(df) * 0.8)
        test = df.iloc[split:]
        predicted = model.predict(scaler.transform(test[FEATURES]))
        expected_move = test["sixty_day_rolling_std"] * math.sqrt(5)
        inside = (test["target"] >= predicted -
                  expected_move) & (test["target"] <= predicted + expected_move)
        coverage = inside.mean()
        coverages.append(coverage)

        print(f"{ticker}: model {model_error:.2%}, baseline {baseline_error:.2%}, "
              f"improvement {improvement:+.2%}, range coverage {coverage:.0%}")

    print(f"Wins: {wins}/{len(improvements)}")
    print(f"Average improvement: {sum(improvements) / len(improvements):+.2%}")
    print(
        f"Average range coverage: {sum(coverages) / len(coverages):.0%}  (target ~68%)")

# This function does the same as above but instead of classifying whether the stock will be
# more or less volatile than the last 5 days, it actually attempts to predict the stock's price using a linera
# regression model. The model is then evaluated to measure its accuracy.


def evaluate_regression(df, model, verbose=True):
    X = df[FEATURES]
    y = df["target"]
    split = int(len(df) * 0.8)
    X_train = X.iloc[:split]
    X_test = X.iloc[split:]
    y_train = y.iloc[:split]
    y_test = y.iloc[split:]

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    model.fit(X_train_scaled, y_train)
    y_prediction = model.predict(X_test_scaled)
    model_error = mean_absolute_error(y_test, y_prediction)
    baseline_error = y_test.abs().mean()
    if verbose:
        print(f"\n--- {type(model).__name__} ---")
        print(f"Model error: {model_error:.2%}")
        print(f"Baseline error: {baseline_error:.2%}")
        print(f"Improvement: {(baseline_error - model_error):+.2%}")
    return model, scaler, model_error, baseline_error

# Helper function to run either of the models which is better since we don't have to write 2 separate
# functions where one runs one model and another runs the other model. The function gets the stock data
# of 12 companies, builds a dataset for each one, and trains the ML model for each one and measures its
# accuracy. We count each iteration as a win if our model accuracy was better than just an educated guess
# (which is the baseline). **This function is just for experimenting, it is not called at all
# by the app.**


def run_models(name, target, model):
    wins = 0
    edges = []
    print(f"\n=== {name} ===")
    for ticker, _ in CANDIDATES:
        history = stocks_data.get_history(ticker, period="5y")
        if history is None:
            print(f"{ticker}: Skipped -- No Data")
            continue
        df = build_features(history["closes"])
        df = target(df)
        model, scaler, accuracy, baseline = train_and_evaluate(
            df, model, verbose=False)
        edge = accuracy - baseline
        edges.append(edge)
        if edge > 0:
            wins += 1
        print(
            f"{ticker}: model {accuracy:.1%}, baseline {baseline:.1%}, edge {edge:+.1%}")
    print(f"Wins: {wins}/{len(edges)}")
    print(f"Average edge: {(sum(edges) / len(edges)):.1%}")

# Function that is called by the app in stockwise_app.py. It gets the history of one company's stock,
# builds a dataframe from it, grabs the most recent row from the dataset which is going to be what
# we are trying to predict. We add the target column to the dataset, and then train a logistic regression
# model on the dataset (80/20) to get the accuracy for the model. We then train the model on the entire
# dataset and try to predict that latest row from earlier and return the results.


def predict_next_week(ticker):
    history = stocks_data.get_history(ticker, period="5y")
    if history is None:
        return None
    features = build_features(history["closes"])

    latest_row = features[FEATURES].iloc[[-1]]
    if latest_row.isna().values.any():
        return None
    labeled = add_volatility_target(features)

    if len(labeled) < 200:
        return None
    _, _, accuracy, baseline = train_and_evaluate(
        labeled, LogisticRegression(), verbose=False)
    X = labeled[FEATURES]
    y = labeled["target"]
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    model = LogisticRegression()
    model.fit(X_scaled, y)
    scaled_latest_row = scaler.transform(latest_row)
    predicted_probability = model.predict_proba(scaled_latest_row)[0][1]
    return {
        "probability": float(predicted_probability),
        "label": "Higher than usual" if predicted_probability > 0.5 else "Lower than usual",
        "accuracy": float(accuracy),
        "baseline": float(baseline),
        "edge": float(accuracy - baseline),
        "reliability": (accuracy - baseline) >= MINIMUM_EDGE
    }

# This function does the exact same thing as the function above (predict_next_week) but instead
# of trying to predict how volatile the stock will be next week, it attempts to predict the
# actual price of the stock next week.


def predict_price(ticker):
    try:
        history = stocks_data.get_history(ticker, period="5y")
        if history is None:
            return None
        features = build_features(history["closes"])
        latest_row = features[FEATURES].iloc[[-1]]
        if latest_row.isna().values.any():
            return None
        labeled = add_return_target(features)
        if len(labeled) < 200:
            return None

        _, _, model_error, baseline_error = evaluate_regression(
            labeled, LinearRegression(), verbose=False)

        scaler = StandardScaler()
        model = LinearRegression()
        model.fit(scaler.fit_transform(labeled[FEATURES]), labeled["target"])
        predicted_return = model.predict(scaler.transform(latest_row))[0]

        last_close = history["closes"][-1]
        move = latest_row["sixty_day_rolling_std"].iloc[0] * math.sqrt(5)
        return {
            "last_close": float(last_close),
            "predicted_price": float(last_close * (1 + predicted_return)),
            "low": float(last_close * (1 + predicted_return - move)),
            "high": float(last_close * (1 + predicted_return + move)),
            "model_error": float(model_error),
            "baseline_error": float(baseline_error),
        }
    except Exception as e:
        print(f"Price prediction error for {ticker}: {e}")
        return None


if __name__ == "__main__":
    run_regression("Price (5-day return)", LinearRegression())
