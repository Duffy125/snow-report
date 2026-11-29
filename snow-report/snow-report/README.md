# Snow Report

Look up snow depth, recent snowfall and a 7-day snow forecast for ski mountains.
Built with Python (Flask), HTML and CSS. No API key needed.

## Run it

You need Python 3.9 or newer. In a terminal, inside this folder:

    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000. On some computers the command is `python3`.

## Test it

    python -m unittest

## Files

| File | What it does |
|---|---|
| `app.py` | Web pages and routes |
| `weather.py` | Gets and converts the snow data |
| `resorts.py` | Mountain list (add yours here) |
| `templates/` | HTML |
| `static/style.css` | Styling |

## About the data

Numbers come from [Open-Meteo](https://open-meteo.com/) weather models. They are
estimates, not measurements reported by resorts, so lifts and trails open are not
included. Mountain coordinates and elevations are approximate.

The free Open-Meteo service is for non-commercial use (under 10,000 calls a day).
A commercial app needs their paid plan. See https://open-meteo.com/en/terms
