"""Network identity and response limits of the live fetchers in point_in_time/market_data.py.

Public-maturity plan D5(a), D6 and P0.6: SEC requests carry the runner's own identifying User-Agent from
IE_SEC_USER_AGENT and refuse to run without one; Yahoo requests identify this software honestly instead of imitating a
browser; and no response is read past a fixed byte limit. Every test replaces `urllib.request.urlopen` with a test
double, so nothing here touches the network.
"""

from __future__ import annotations

import io
import os
import unittest
from unittest import mock

from investment_engine.point_in_time import market_data
from investment_engine.point_in_time.market_data import (
    SEC_USER_AGENT,
    SEC_USER_AGENT_ENV_VAR,
    YAHOO_USER_AGENT,
    ResponseTooLargeError,
    SecUserAgentNotConfiguredError,
    fetch_filing_accepted_at,
    fetch_historical_daily_bars,
    fetch_recent_quote,
    fetch_xbrl_concept,
    sec_user_agent,
)

_IDENTITY = "Example Research research@example.org"


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _urlopen_returning(body: bytes):
    return mock.patch("urllib.request.urlopen", side_effect=lambda req, timeout: _Response(body))


def _environment(value):
    env = {k: v for k, v in os.environ.items() if k != SEC_USER_AGENT_ENV_VAR}
    if value is not None:
        env[SEC_USER_AGENT_ENV_VAR] = value
    return mock.patch.dict(os.environ, env, clear=True)


def _sent_user_agent(urlopen) -> str:
    (request,), _ = urlopen.call_args
    return request.get_header("User-agent")


class SecUserAgentTests(unittest.TestCase):
    def test_refused_when_unset_blank_the_placeholder_or_without_an_email_address(self) -> None:
        for value in (None, "", "   ", SEC_USER_AGENT, "Example Research"):
            with self.subTest(value=value), _environment(value):
                with self.assertRaisesRegex(SecUserAgentNotConfiguredError, SEC_USER_AGENT_ENV_VAR):
                    sec_user_agent()

    def test_an_identifying_value_is_used_as_given(self) -> None:
        with _environment(f"  {_IDENTITY} "):
            self.assertEqual(sec_user_agent(), _IDENTITY)

    def test_both_sec_fetches_refuse_before_any_network_access(self) -> None:
        for value in (None, SEC_USER_AGENT):
            with self.subTest(value=value), _environment(value), _urlopen_returning(b"{}") as urlopen:
                with self.assertRaises(SecUserAgentNotConfiguredError):
                    fetch_xbrl_concept(320193, "us-gaap", "Revenues")
                with self.assertRaises(SecUserAgentNotConfiguredError):
                    fetch_filing_accepted_at(320193, "0000320193-26-000001")
                urlopen.assert_not_called()

    def test_both_sec_fetches_send_the_configured_identity(self) -> None:
        with _environment(_IDENTITY):
            with _urlopen_returning(b"{}") as urlopen:
                fetch_xbrl_concept(320193, "us-gaap", "Revenues")
                self.assertEqual(_sent_user_agent(urlopen), _IDENTITY)
            with _urlopen_returning(b"<ACCEPTANCE-DATETIME>20260224161530\n") as urlopen:
                fetch_filing_accepted_at(320193, "0000320193-26-000001")
                self.assertEqual(_sent_user_agent(urlopen), _IDENTITY)


class YahooUserAgentTests(unittest.TestCase):
    def test_yahoo_requests_identify_this_software_and_do_not_imitate_a_browser(self) -> None:
        self.assertIn("investment-engine", YAHOO_USER_AGENT)
        self.assertNotIn("Mozilla", YAHOO_USER_AGENT)
        for fetch in (lambda: fetch_recent_quote("SYNTH"), lambda: fetch_historical_daily_bars("SYNTH", period1=0, period2=1)):
            with _urlopen_returning(b"{}") as urlopen:
                fetch()
                self.assertEqual(_sent_user_agent(urlopen), YAHOO_USER_AGENT)

    def test_yahoo_requests_need_no_sec_identity(self) -> None:
        with _environment(None), _urlopen_returning(b"{}"):
            self.assertEqual(fetch_recent_quote("SYNTH"), {})


class ResponseLimitTests(unittest.TestCase):
    def test_a_yahoo_response_at_the_limit_is_read_and_one_byte_over_is_refused(self) -> None:
        body = b'{"chart": "x"}'
        with mock.patch.object(market_data, "YAHOO_CHART_MAX_BYTES", len(body)), _urlopen_returning(body):
            self.assertEqual(fetch_recent_quote("SYNTH"), {"chart": "x"})
        with mock.patch.object(market_data, "YAHOO_CHART_MAX_BYTES", len(body) - 1), _urlopen_returning(body):
            with self.assertRaises(ResponseTooLargeError):
                fetch_historical_daily_bars("SYNTH", period1=0, period2=1)

    def test_an_sec_concept_response_over_the_limit_is_refused(self) -> None:
        with _environment(_IDENTITY), mock.patch.object(market_data, "SEC_CONCEPT_MAX_BYTES", 1), _urlopen_returning(b"{}"):
            with self.assertRaises(ResponseTooLargeError):
                fetch_xbrl_concept(320193, "us-gaap", "Revenues")

    def test_the_filing_header_read_stops_at_the_requested_range_even_if_the_server_ignores_it(self) -> None:
        inside = b"<SEC-HEADER>\n<ACCEPTANCE-DATETIME>20260224161530\n" + b"x" * 10_000
        outside = b"x" * market_data.FILING_HEADER_MAX_BYTES + b"<ACCEPTANCE-DATETIME>20260224161530\n"
        with _environment(_IDENTITY):
            with _urlopen_returning(inside) as urlopen:
                self.assertIsNotNone(fetch_filing_accepted_at(320193, "0000320193-26-000001"))
                (request,), _ = urlopen.call_args
                self.assertEqual(request.get_header("Range"), "bytes=0-2000")
            with _urlopen_returning(outside):
                self.assertIsNone(fetch_filing_accepted_at(320193, "0000320193-26-000001"))


if __name__ == "__main__":
    unittest.main()
