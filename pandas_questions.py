"""Plotting referendum results in pandas.

This script loads referendum results, aggregates them by region,
and plots the results on a geographic map using geopandas.
"""

import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt


def load_data():
    """Load data from the CSV files referendum/regions/departments."""
    referendum = pd.read_csv("data/referendum.csv", sep=";")
    regions = pd.read_csv("data/regions.csv")
    departments = pd.read_csv("data/departments.csv")
    return referendum, regions, departments


def merge_regions_and_departments(regions, departments):
    """Merge regions and departments in one DataFrame.

    The columns in the final DataFrame should be:
    ['code_reg', 'name_reg', 'code_dep', 'name_dep']
    """
    regions_renamed = regions.rename(
        columns={"code": "code_reg", "name": "name_reg"}
    )
    departments_renamed = departments.rename(
        columns={"code": "code_dep", "name": "name_dep"}
    )

    merged = pd.merge(
        regions_renamed,
        departments_renamed,
        left_on="code_reg",
        right_on="region_code",
    )

    return merged[["code_reg", "name_reg", "code_dep", "name_dep"]]


def merge_referendum_and_areas(referendum, regions_and_departments):
    """Merge referendum and regions_and_departments in one DataFrame.

    Lines related to DOM-TOM-COM departments and French living abroad
    (codes containing 'Z') are dropped.
    """
    referendum["Department code"] = (
        referendum["Department code"].astype(str).str.zfill(3)
    )
    regions_and_departments["code_dep"] = (
        regions_and_departments["code_dep"].astype(str).str.zfill(3)
    )

    referendum_filtered = referendum[
        ~referendum["Department code"].str.contains("Z", na=False)
    ]

    merged = pd.merge(
        referendum_filtered,
        regions_and_departments,
        left_on="Department code",
        right_on="code_dep",
    )

    return merged


def compute_referendum_result_by_regions(referendum_and_areas):
    """Return a table with the absolute count for each region.

    The returned DataFrame is indexed by `code_reg` and has columns:
    ['name_reg', 'Registered', 'Abstentions', 'Null',
     'Choice A', 'Choice B']
    """
    return referendum_and_areas.groupby("code_reg").agg(
        {
            "name_reg": "first",
            "Registered": "sum",
            "Abstentions": "sum",
            "Null": "sum",
            "Choice A": "sum",
            "Choice B": "sum",
        }
    )


def plot_referendum_map(referendum_result_by_regions):
    """Plot a map with the results from the referendum.

    The map displays the ratio of 'Choice A' over expressed ballots.
    Returns a GeoDataFrame with a 'ratio' column.
    """
    regions_gdf = gpd.read_file("data/regions.geojson").rename(
        columns={"code": "code_reg"}
    )

    result_gdf = regions_gdf.merge(
        referendum_result_by_regions,
        on="code_reg",
    )

    total_votes = result_gdf["Choice A"] + result_gdf["Choice B"]
    result_gdf["ratio"] = result_gdf["Choice A"] / total_votes.where(
        total_votes > 0,
        1,
    )

    ax = result_gdf.plot(
        column="ratio",
        legend=True,
        figsize=(10, 10),
        cmap="RdYlBu_r",
        legend_kwds={
            "label": "Ratio 'Choice A'",
            "orientation": "horizontal",
        },
    )

    ax.set_title("Referendum Results by Region", fontsize=15)
    plt.tight_layout()

    return result_gdf


if __name__ == "__main__":
    referendum, df_reg, df_dep = load_data()
    regions_and_departments = merge_regions_and_departments(df_reg, df_dep)
    referendum_and_areas = merge_referendum_and_areas(
        referendum,
        regions_and_departments,
    )
    referendum_results = compute_referendum_result_by_regions(
        referendum_and_areas
    )

    print(referendum_results)
    plot_referendum_map(referendum_results)
    plt.show()
