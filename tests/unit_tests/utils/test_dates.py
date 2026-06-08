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

import freezegun
import pytest
import pytz

from superset.utils.dates import datetime_to_epoch, EPOCH, now_as_float


def test_datetime_to_epoch_naive_epoch():
    result = datetime_to_epoch(EPOCH)
    assert result == 0.0


def test_datetime_to_epoch_naive_known_timestamp():
    # 2020-01-01 00:00:00 UTC == 1577836800000 ms
    dttm = datetime(2020, 1, 1, 0, 0, 0)
    assert datetime_to_epoch(dttm) == 1577836800000.0


def test_datetime_to_epoch_naive_with_microseconds():
    dttm = datetime(1970, 1, 1, 0, 0, 1, 500000)
    assert datetime_to_epoch(dttm) == 1500.0


def test_datetime_to_epoch_aware_utc():
    dttm = pytz.utc.localize(datetime(2020, 1, 1, 0, 0, 0))
    assert datetime_to_epoch(dttm) == 1577836800000.0


def test_datetime_to_epoch_aware_non_utc():
    # US/Eastern is UTC-5, so 2020-01-01 05:00 EST == 2020-01-01 10:00 UTC
    eastern = pytz.timezone("US/Eastern")
    dttm = eastern.localize(datetime(2020, 1, 1, 5, 0, 0))
    expected = datetime_to_epoch(pytz.utc.localize(datetime(2020, 1, 1, 10, 0, 0)))
    assert datetime_to_epoch(dttm) == expected


def test_datetime_to_epoch_aware_epoch():
    dttm = pytz.utc.localize(EPOCH)
    assert datetime_to_epoch(dttm) == 0.0


def test_datetime_to_epoch_aware_positive_offset():
    # Asia/Kolkata is UTC+5:30
    kolkata = pytz.timezone("Asia/Kolkata")
    dttm = kolkata.localize(datetime(2020, 1, 1, 5, 30, 0))
    # 2020-01-01 05:30 IST == 2020-01-01 00:00 UTC
    assert datetime_to_epoch(dttm) == 1577836800000.0


@pytest.mark.parametrize(
    "dttm,expected_ms",
    [
        (datetime(1970, 1, 1, 0, 0, 0), 0.0),
        (datetime(1970, 1, 1, 0, 0, 1), 1000.0),
        (datetime(1970, 1, 1, 1, 0, 0), 3600000.0),
        (datetime(2000, 1, 1, 0, 0, 0), 946684800000.0),
    ],
)
def test_datetime_to_epoch_naive_parametrized(
    dttm: datetime, expected_ms: float
) -> None:
    assert datetime_to_epoch(dttm) == expected_ms


def test_datetime_to_epoch_before_epoch():
    dttm = datetime(1969, 12, 31, 23, 59, 59)
    assert datetime_to_epoch(dttm) == -1000.0


def test_datetime_to_epoch_aware_matches_naive_for_utc():
    naive = datetime(2021, 6, 15, 12, 30, 0)
    aware = pytz.utc.localize(naive)
    assert datetime_to_epoch(naive) == datetime_to_epoch(aware)


def test_now_as_float_returns_frozen_time():
    with freezegun.freeze_time("2023-06-15 12:00:00"):
        result = now_as_float()
        expected = datetime_to_epoch(datetime(2023, 6, 15, 12, 0, 0))
        assert result == expected


def test_now_as_float_returns_float():
    with freezegun.freeze_time("2024-01-01 00:00:00"):
        assert isinstance(now_as_float(), float)


def test_epoch_constant():
    assert EPOCH == datetime(1970, 1, 1)
    assert EPOCH.tzinfo is None
