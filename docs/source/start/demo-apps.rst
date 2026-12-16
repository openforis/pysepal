Demo apps
=========

The `demo_apps <https://github.com/openforis/pysepal/tree/main/demo_apps>`__ folder of the repository holds working apps built on :code:`pysepal`. Read them before you start your own module: each one is small, and each one runs under both Solara and Voila.

- `solara_map_app <https://github.com/openforis/pysepal/tree/main/demo_apps/solara_map_app>`__: what a real SEPAL module needs. AOI selection, processing with progress notifications, map layers, a legend, Earth Engine / Drive / SEPAL exports and the file inputs, in one :code:`MapApp`. Needs SEPAL credentials.
- `solara_aoi_app <https://github.com/openforis/pysepal/tree/main/demo_apps/solara_aoi_app>`__: save an area of interest and restore it. No credentials.
- `solara_aoi_gee_app <https://github.com/openforis/pysepal/tree/main/demo_apps/solara_aoi_gee_app>`__: the same save and restore with Earth Engine. Needs SEPAL credentials.
- `solara_raster_app <https://github.com/openforis/pysepal/tree/main/demo_apps/solara_raster_app>`__: local rasters on the map. No credentials.
- `solara_vector_app <https://github.com/openforis/pysepal/tree/main/demo_apps/solara_vector_app>`__: local vector tiles from a PMTiles archive. No credentials.
- `solara_chart_app <https://github.com/openforis/pysepal/tree/main/demo_apps/solara_chart_app>`__: a chart in every place an app can mount one. No credentials.

Run them all from one gallery, from the root of a clone of the repository:

.. code-block:: bash

    ./run_solara.sh demo_apps/gallery.py --port 8901

`demo_apps/README.md <https://github.com/openforis/pysepal/blob/main/demo_apps/README.md>`__ explains how to run one demo alone, or under Voila.
