"""Snow report web app. Run with: python app.py"""
from flask import Flask, abort, render_template, request

import resorts
import weather

app = Flask(__name__)
FEET_TO_METERS = 0.3048


def chosen_units():
    return "metric" if request.args.get("units") == "metric" else "imperial"


@app.route("/")
def home():
    return render_template("index.html", resorts=resorts.RESORTS)


@app.route("/search")
def search():
    query = request.args.get("q", "").strip()[:80]
    matches, places, error = [], [], None
    if len(query) >= 2:
        matches = resorts.search(query)
        try:
            places = weather.find_places(query)
        except weather.WeatherError as exc:
            error = str(exc)
    return render_template("search.html", query=query, matches=matches,
                           places=places, error=error)


def show_report(title, subtitle, lat, lon, elevation_m=None, **page):
    units = chosen_units()
    report, error, status = None, None, 200
    try:
        report = weather.get_report(lat, lon, elevation_m, units)
    except weather.WeatherError as exc:
        error, status = str(exc), 502
    return render_template("report.html", title=title, subtitle=subtitle,
                           report=report, error=error, units=units, **page), status


@app.route("/resort/<slug>")
def resort_report(slug):
    resort = resorts.BY_SLUG.get(slug)
    if resort is None:
        abort(404)
    level = "base" if request.args.get("level") == "base" else "summit"
    feet = resort[f"{level}_ft"]
    if chosen_units() == "metric":
        height = f"{round(feet * FEET_TO_METERS):,} m"
    else:
        height = f"{feet:,} ft"
    return show_report(resort["name"], f"{resort['region']} · {level.title()} at about {height}",
                       resort["lat"], resort["lon"], feet * FEET_TO_METERS,
                       level=level, link_args={"slug": slug}, endpoint="resort_report")


@app.route("/place")
def place_report():
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)
    # These comparisons are also False for "nan", so bad values are rejected
    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        abort(404)
    name = request.args.get("name", "Selected location")[:80]
    return show_report(name, f"{lat:.3f}, {lon:.3f}", lat, lon, level=None,
                       link_args={"lat": lat, "lon": lon, "name": name},
                       endpoint="place_report")


@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=False, port=5000)
