"""Offline coverage for the Yahoo SDK transport used by company news."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import yfinance as yf


class TestCompanyNewsTransport(unittest.TestCase):
    def test_news_tabs_preserve_the_article(self):
        url = "https://example.com/article"
        asset = {
            "__typename": "Story",
            "id": "article-1",
            "title": "Company release",
            "contentAttributes": {
                "publishTime": "2026-11-19T12:00:00Z",
                "canonicalUrl": url,
                "provider": {"displayName": "Fixture publisher"},
            },
        }
        page = {
            "edges": [{"node": {"asset": asset}}],
            "pageInfo": {"hasNextPage": False},
        }
        response = SimpleNamespace(
            text="", json=lambda: {"data": {"lightyearList": {"main": page}}}
        )
        for tab, stream in (
            ("news", "news"),
            ("all", "all"),
            ("press releases", "pressrelease"),
        ):
            with self.subTest(tab=tab):
                ticker = yf.Ticker("AAPL")
                with patch.object(ticker._data, "post", return_value=response) as post:
                    articles = ticker.get_news(count=1, tab=tab)
                args, kwargs = post.call_args
                self.assertEqual(args[0], "https://nexus-finance-prod.media.yahoo.com/")
                self.assertEqual(kwargs["body"]["operationName"], "FinanceTickerListNews")
                slug = kwargs["body"]["variables"]["listInput"]["slug"]
                self.assertTrue(slug.endswith("ticker-" + stream))
                self.assertEqual(len(articles), 1)
                self.assertEqual(articles[0]["content"]["title"], asset["title"])
                self.assertEqual(articles[0]["content"]["canonicalUrl"]["url"], url)
