"""Offline tests using made-up weather data. Run with: python -m unittest"""
import unittest
from unittest.mock import patch
from urllib.error import URLError

import weather
from app import app

SAMPLE = {
    "timezone_abbreviation": "PST",
    "current": {"time": "2026-01-10T08:15", "temperature_2m": -5.0,
                "apparent_temperature": -11.0, "weather_code": 73,
                "wind_speed_10m": 20.0, "wind_gusts_10m": 40.0, "snow_depth": 1.0},
    "daily": {
        "time": [f"2026-01-{d:02d}" for d in range(7, 17)],
        "weather_code": [3, 71, 75, 73, 85, 2, 0, 3, 71, 1],
        "temperature_2m_max": [0.0] * 10,
        "temperature_2m_min": [-10.0] * 10,
        "snowfall_sum": [0, 2.54, 25.4, 12.7, 5.08, 0, 0, 0, 2.54, 0],
        "wind_gusts_10m_max": [50.0] * 10,
    },
}


class ReportTests(unittest.TestCase):
    def test_imperial_conversion_and_totals(self):
        r = weather.build_report(SAMPLE)
        self.assertEqual((r["depth"], r["temp"]), (39, 23))
        self.assertEqual((r["past_total"], r["next_total"]), (11.0, 8.0))
        self.assertEqual((r["past_days"], r["forecast_days"]), (3, 7))

    def test_metric(self):
        r = weather.build_report(SAMPLE, "metric")
        self.assertEqual((r["depth"], r["temp"], r["u"]["snow"]), (100, -5, "cm"))

    def test_missing_values_are_not_shown_as_zero(self):
        data = {**SAMPLE, "current": {**SAMPLE["current"], "snow_depth": None},
                "daily": {**SAMPLE["daily"], "snowfall_sum": [None] * 10}}
        r = weather.build_report(data)
        self.assertIsNone(r["depth"])
        self.assertIsNone(r["past_total"])

    def test_bad_data(self):
        with self.assertRaises(weather.WeatherError):
            weather.build_report({"error": True})


class PageTests(unittest.TestCase):
    def setUp(self):
        weather._cache.clear()
        self.client = app.test_client()

    def test_home(self):
        self.assertIn(b"Mammoth Mountain", self.client.get("/").data)

    @patch("weather._get_json", return_value=SAMPLE)
    def test_report_pages(self, _mock):
        for url in ("/resort/mammoth", "/resort/mammoth?level=base&units=metric",
                    "/place?lat=45&lon=7&name=Test"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    @patch("weather.urlopen", side_effect=URLError("offline"))
    def test_service_down(self, _mock):
        self.assertEqual(self.client.get("/resort/vail").status_code, 502)
        page = self.client.get("/search?q=vail")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"/resort/vail", page.data)  # built-in list still works

    @patch("weather._get_json", return_value={"results": [
        {"name": "<script>x</script>", "latitude": 1, "longitude": 2}]})
    def test_search_escapes_text(self, _mock):
        page = self.client.get("/search?q=xx").data
        self.assertNotIn(b"<script>x", page)

    def test_not_found(self):
        for url in ("/resort/nope", "/place", "/place?lat=nan&lon=2", "/place?lat=99&lon=2"):
            self.assertEqual(self.client.get(url).status_code, 404, url)


if __name__ == "__main__":
    unittest.main()
