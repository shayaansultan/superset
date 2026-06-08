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
"""Tests for superset.utils.dates module."""

from datetime import datetime, timezone
from unittest.mock import patch

import pytz

from superset.utils.dates import datetime_to_epoch, EPOCH, now_as_float


def test_epoch_constant() -> None:
    """EPOCH is the Unix epoch as a naive datetime."""
    assert EPOCH == datetime(1970, 1, 1)
    assert EPOCH.tzinfo is None


def test_datetime_to_epoch_naive_epoch() -> None:
    """Naive epoch datetime returns 0 ms."""
    assert datetime_to_epoch(datetime(1970, 1, 1)) == 0.0


def test_datetime_to_epoch_naive_known_value() -> None:
    """Naive datetime converts to expected milliseconds."""
    # 2020-01-01T00:00:00 = 1577836800000 ms since epoch
    dttm = datetime(2020, 1, 1, 0, 0, 0)
    assert datetime_to_epoch(dttm) == 1577836800000.0


def test_datetime_to_epoch_naive_with_microseconds() -> None:
    """Sub-second precision is preserved in milliseconds."""
    dttm = datetime(1970, 1, 1, 0, 0, 1, 500000)  # 1.5 seconds
    assert datetime_to_epoch(dttm) == 1500.0


def test_datetime_to_epoch_tz_aware_utc() -> None:
    """UTC-aware datetime returns the same result as the equivalent naive one."""
    dttm_utc = datetime(2020, 1, 1, 0, 0, 0, tzinfo=pytz.utc)
    assert datetime_to_epoch(dttm_utc) == 1577836800000.0


def test_datetime_to_epoch_tz_aware_non_utc() -> None:
    """Non-UTC aware datetime is converted to UTC before computing epoch ms."""
    eastern = pytz.timezone("US/Eastern")
    # 2020-01-01 05:00 EST == 2020-01-01 10:00 UTC
    dttm = eastern.localize(datetime(2020, 1, 1, 5, 0, 0))
    expected_utc = datetime(2020, 1, 1, 10, 0, 0)
    assert datetime_to_epoch(dttm) == datetime_to_epoch(expected_utc)


def test_datetime_to_epoch_tz_aware_stdlib_timezone() -> None:
    """Works with stdlib timezone objects, not just pytz."""
    dttm = datetime(2020, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    assert datetime_to_epoch(dttm) == 1577836800000.0


def test_datetime_to_epoch_tz_aware_epoch() -> None:
    """TZ-aware epoch returns 0 ms."""
    dttm = datetime(1970, 1, 1, tzinfo=pytz.utc)
    assert datetime_to_epoch(dttm) == 0.0


def test_datetime_to_epoch_negative() -> None:
    """Dates before epoch produce negative milliseconds."""
    dttm = datetime(1969, 12, 31, 0, 0, 0)
    assert datetime_to_epoch(dttm) == -86400000.0


def test_now_as_float_deterministic() -> None:
    """now_as_float returns epoch ms for the frozen time."""
    frozen = datetime(2025, 6, 1, 12, 0, 0)
    expected = datetime_to_epoch(frozen)
    with patch("superset.utils.dates.datetime") as mock_dt:
        mock_dt.utcnow.return_value = frozen
        # Keep the real EPOCH usable inside datetime_to_epoch
        mock_dt.side_effect = lambda *a, **kw: datetime(*a, **kw)
        assert now_as_float() == expected
