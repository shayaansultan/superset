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
"""
Tests for _append_columns and pd.concat usage that replaced the deprecated
pandas DataFrame.append() method (removed in pandas 2.0).
"""

import numpy as np
import pandas as pd
from pandas import DataFrame

from superset.utils.pandas_postprocessing.utils import _append_columns


def test_append_columns_overwrite() -> None:
    """_append_columns overwrites existing column values when column mappings
    have identical keys and values."""
    base_df = DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    append_df = DataFrame({"b": [7, 8, 9]})

    result = _append_columns(base_df, append_df, columns={"b": "b"})

    assert result.columns.tolist() == ["a", "b"]
    assert result["b"].tolist() == [7, 8, 9]
    # original should be unchanged
    assert base_df["b"].tolist() == [4, 5, 6]


def test_append_columns_rename() -> None:
    """_append_columns adds a new column when source and target names differ."""
    base_df = DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    append_df = DataFrame({"b": [7, 8, 9]})

    result = _append_columns(base_df, append_df, columns={"b": "c"})

    assert result.columns.tolist() == ["a", "b", "c"]
    assert result["b"].tolist() == [4, 5, 6]
    assert result["c"].tolist() == [7, 8, 9]


def test_append_columns_no_side_effects() -> None:
    """_append_columns does not mutate the base DataFrame."""
    base_df = DataFrame({"x": [10, 20], "y": [30, 40]})
    append_df = DataFrame({"y": [50, 60]})
    original_base = base_df.copy()

    _append_columns(base_df, append_df, columns={"y": "y"})

    assert base_df.equals(original_base)


def test_pd_concat_replaces_dataframe_append() -> None:
    """pd.concat replicates deprecated DataFrame.append() behavior for
    combining rows from two DataFrames."""
    df1 = DataFrame({"col_a": [1, 2], "col_b": ["x", "y"]})
    df2 = DataFrame({"col_a": [3, 4], "col_b": ["z", "w"]})

    result = pd.concat([df1, df2], ignore_index=True)

    expected = DataFrame({"col_a": [1, 2, 3, 4], "col_b": ["x", "y", "z", "w"]})
    assert result.equals(expected)
    assert result.index.tolist() == [0, 1, 2, 3]


def test_pd_concat_preserves_dtypes() -> None:
    """pd.concat preserves dtypes when combining DataFrames, matching the
    behavior of the removed DataFrame.append()."""
    df1 = DataFrame(
        {"int_col": pd.array([1, 2], dtype="int64"), "float_col": [1.0, 2.0]}
    )
    df2 = DataFrame(
        {"int_col": pd.array([3, 4], dtype="int64"), "float_col": [3.0, 4.0]}
    )

    result = pd.concat([df1, df2], ignore_index=True)

    assert result["int_col"].dtype == np.dtype("int64")
    assert result["float_col"].dtype == np.dtype("float64")


def test_pd_concat_with_mismatched_columns() -> None:
    """pd.concat handles DataFrames with different columns by filling missing
    values with NaN, replicating deprecated DataFrame.append() behavior."""
    df1 = DataFrame({"a": [1, 2], "b": [3, 4]})
    df2 = DataFrame({"a": [5, 6], "c": [7, 8]})

    result = pd.concat([df1, df2], ignore_index=True)

    assert sorted(result.columns.tolist()) == ["a", "b", "c"]
    assert result["a"].tolist() == [1, 2, 5, 6]
    assert pd.isna(result.loc[2, "b"])
    assert pd.isna(result.loc[0, "c"])
