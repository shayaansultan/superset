# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.
"""Unit tests for superset.utils.dates module."""

from datetime import datetime
from unittest.mock import patch

import pytest
import pytz

from superset.utils.dates import datetime_to_epoch, EPOCH, now_as_float


def test_epoch_constant() -> None:
    assert EPOCH == datetime(1970, 1, 1)
    assert EPOCH.tzinfo is None


def test_datetime_to_epoch_naive_at_epoch() -> None:
    result = datetime_to_epoch(datetime(1970, 1, 1))
    assert result == 0.0


def test_datetime_to_epoch_naive_known_value() -> None:
    # 2000-01-01T00:00:00 = 946684800 seconds since epoch = 946684800000 ms
    result = datetime_to_epoch(datetime(2000, 1, 1))
    assert result == 946_684_800_000.0


def test_datetime_to_epoch_naive_with_subseconds() -> None:
    # 500_000 microseconds = 0.5 seconds = 500 ms
    result = datetime_to_epoch(datetime(1970, 1, 1, 0, 0, 0, 500_000))
    assert result == 500.0


def test_datetime_to_epoch_naive_before_epoch() -> None:
    result = datetime_to_epoch(datetime(1969, 12, 31, 23, 59, 59))
    assert result == -1000.0


@pytest.mark.parametrize(
    "tz",
    [
        pytz.utc,
        pytz.timezone("US/Eastern"),
        pytz.timezone("Asia/Tokyo"),
        pytz.timezone("Europe/London"),
    ],
)
def test_datetime_to_epoch_tz_aware_at_epoch(tz: pytz.BaseTzInfo) -> None:
    dttm = datetime(1970, 1, 1, tzinfo=pytz.utc).astimezone(tz)
    result = datetime_to_epoch(dttm)
    assert result == 0.0


def test_datetime_to_epoch_utc_known_value() -> None:
    dttm = pytz.utc.localize(datetime(2000, 1, 1))
    result = datetime_to_epoch(dttm)
    assert result == 946_684_800_000.0


def test_datetime_to_epoch_nonutc_matches_utc() -> None:
    utc_dt = pytz.utc.localize(datetime(2023, 6, 15, 12, 0, 0))
    eastern = pytz.timezone("US/Eastern")
    eastern_dt = utc_dt.astimezone(eastern)
    assert datetime_to_epoch(utc_dt) == datetime_to_epoch(eastern_dt)


def test_datetime_to_epoch_returns_float() -> None:
    result = datetime_to_epoch(datetime(2020, 1, 1))
    assert isinstance(result, float)


def test_datetime_to_epoch_result_is_milliseconds() -> None:
    # 1 second after epoch = 1000 ms
    result = datetime_to_epoch(datetime(1970, 1, 1, 0, 0, 1))
    assert result == 1000.0


def test_now_as_float_returns_float() -> None:
    result = now_as_float()
    assert isinstance(result, float)


def test_now_as_float_deterministic() -> None:
    frozen = datetime(2024, 1, 15, 12, 0, 0)
    expected = datetime_to_epoch(frozen)
    with patch("superset.utils.dates.datetime") as mock_dt:
        mock_dt.utcnow.return_value = frozen
        # Keep the real EPOCH accessible for the subtraction inside
        # datetime_to_epoch; the mock only affects utcnow.
        mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
        result = now_as_float()
    assert result == expected
