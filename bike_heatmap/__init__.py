"""Dash wrapper for the project's React heatmap."""

from dash.development.base_component import Component

__version__ = "1.0.0"
_js_dist = [{"relative_package_path": "heatmap.js", "namespace": "bike_heatmap"}]


class BikeHeatmap(Component):
    """Render hourly cells, exposing the selected weekday/hour through Dash."""

    _namespace = "bike_heatmap"
    _type = "BikeHeatmap"
    _children_props = []
    _base_nodes = ["children"]

    def __init__(self, *, id, cells=None, selection=None):
        self._prop_names = ["id", "cells", "selection"]
        self._valid_wildcard_attributes = []
        self.available_properties = self._prop_names
        self.available_wildcard_properties = []
        super().__init__(id=id, cells=cells, selection=selection)
