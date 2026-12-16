Map visualization
*****************

In this section, you will find information related to map visualization. In the :ref:`first section <geeraster>` you will learn how to set the styles to a GEE image fully compatible with both SEPAL and pysepal, and in the :ref:`last section <geevector>`, you will find the info about the default and custom styles that can be applied to :code:`pysepal.mapping.SepalMap`.

.. _geeraster:

Set EE Image visualization
==========================


In the current release of SEPAL, Custom assets can be displayed in the main interface to overlay different information in the same place.
As the main goal of this library is to create assets in the the SEPAL framework and as :code:`pysepal` is bound to GEE for many modules, we will present you here the different way of creating an :code:`Image` asset that can be automatically displayed in SEPAL and remain consistent with what you display in your app.

Create a visualization
``````````````````````

To create an :code:`ee.Image` compatible with the visualization tool of SEPAL, add properties to the :code:`ee.Image` with :code:`set_viz_params`. It returns a new image and leaves the original unchanged:

.. code-block:: python

    from pysepal.mapping import set_viz_params

    image = ...  # an ee.Image created by previous scripts

    image = set_viz_params(
        image,
        name="Classification",
        type="rgb",
        bands=["red", "blue", "green"],
        min=0,
        max=2000,
    )

It writes the same flat properties you can set by hand with :code:`image.set`:

.. code-block:: python

    image = image.set({
        "visualization_0_name": "Classification",
        "visualization_0_bands": "red,blue,green",
        "visualization_0_type": "rgb",
        "visualization_0_min": "0",
        "visualization_0_max": "2000"
    })

:code:`SepalMap.add_ee_layer` reads these properties when it gets no :code:`vis_params`, and an Earth Engine asset export keeps them.

.. note::

    You can set as many visualizations as you want. Each one has its own ID number and SEPAL reads each one separately. With :code:`set_viz_params`, pass a different :code:`index` for each one.

Each key of this dictionary should start with :code:`visualization_<number>_<keyword>: <value>` with:

-   :code:`number`: the visualization ID number
-   :code:`keyword`: the keyword to specify the visualization property you want to set
-   :code:`value`: the value of the property set as a string. if multiple value need to be set (e.g :code:`bands`) they need to be split using comas in the same string.

.. note::

    In the next parts only the keywords will be specified.
    To reproduce our example you can check the following asset: :code:`users/wiell/forum/visualization_example`

.. figure:: ../_image/tutorials/create_asset/all_viz_example.png
   :alt: all viz example
   :align: center

Visualization types
```````````````````

RGB false colors
----------------
This is setting a 3 bands false color visualization. Each band will be represented as red green and blue (respectively) on the final display. It is compulsory to set at least the **type** key to :code:`rgb`. The other available keys are the following:

-   **name**: The name that will be displayed in the SEPAL interface.
-   **bands**: The 3 bands to display. Each one **must** correspond to an existing band in your image. It can be numbers or names.
-   **gamma**: Set the gamma of the image. It should be a float.
-   **min**: The minimal value to use in all bands or the minimal value to use in each band. Use comas to separate the different values.
-   **max**: The maximal value to use in all bands or the maximal value to use in each band. Use comas to separate the different values.
-   **inverted**: Boolean, whether or not the bands should be read inverted. Can also be set individually for each band using comas.

An example of Image property using the example asset:

.. code-block:: json

    {
        "visualization_0_type": "rgb",
        "visualization_0_name": "RGB",
        "visualization_0_bands": "red,green,blue",
        "visualization_0_gamma": "1.2",
        "visualization_0_min": "0",
        "visualization_0_max": "2000"
    }

and the corresponding display:

.. figure:: ../_image/tutorials/create_asset/viz_rgb.png
   :alt: rgb display
   :align: center


HSV false colors
----------------

This is setting 3 band false color visualization. Each band will be represented as Hue Saturation and Value (respectively) on the final display. It is compulsory to set at least the **type** key to :code:`hsv`. The other available keys are the following:

-   **name**: The name that will be displayed in the SEPAL interface.
-   **bands**: The 3 bands to display. each one **must** correspond to an existing band in your image. It can be numbers or names.
-   **min**: The minimal value to use in all bands or the minimal value to use in each band. Use comas to separate the different values.
-   **max**: The maximal value to use in all bands or the maximal value to use in each band. Use comas to separate the different values.
-   **inverted**: Boolean, whether or not the bands should be read inverted. Can also be set individually for each band using comas.

An example of Image property using the example asset:

.. code-block:: json

    {
        "visualization_0_type": "hsv",
        "visualization_0_name": "NDWI harmonics",
        "visualization_0_bands": "ndwi_phase_1,ndwi_amplitude_1,ndwi_rmse",
        "visualization_0_inverted": "false,false,true",
        "visualization_0_min": "-2.1875,352,320",
        "visualization_0_max": "2.40625,3296,1792"
    }

and the corresponding display:

.. figure:: ../_image/tutorials/create_asset/viz_hsv.png
   :alt: rgb display
   :align: center

Single band continuous
----------------------

This is setting single band ramp color visualization. The band will be represented with the selected colormap on the final display. It is compulsory to set at least the **type** key to :code:`continuous`. The other available keys are the following:

-   **name**: The name that will be displayed in the SEPAL interface.
-   **bands**: The band to display. It **must** correspond to an existing band in your image. It can be numbers or names.
-   **min**: The minimal value to use for the band.
-   **max**: the maximal value to use for the band.
-   **palette**: The colors to use in the ramp. They should be set as hex (e.g. #000000) values separated with comas.

An example of Image property using the example asset:

.. code-block:: json

    {
        "visualization_0_type": "continuous",
        "visualization_0_name": "NDWI",
        "visualization_0_bands": "ndwi",
        "visualization_0_palette": "#042333,#2c3395,#744992,#b15f82,#eb7958",
        "visualization_0_max": "6610",
        "visualization_0_min": "-8450"
    }

and the corresponding display:

.. figure:: ../_image/tutorials/create_asset/viz_ramp.png
   :alt: rgb display
   :align: center

Single band categorical
-----------------------

This is setting single band categorical visualization. The band will be represented with the selected colors for each value on the final display. It is compulsory to set at least the **type** key to :code:`categorical`. The other available keys are the following:

-   **name**: the name that will be displayed in the SEPAL interface.
-   **bands**: the band to display. It **must** correspond to an existing band in your image. It can be numbers or names.
-   **palette**: The colors to use in the ramp. They should be set as hex values (e.g. #000000) separated with comas.
-   **labels**: The labels of each category. Use names separated with comas.
-   **values**: the values of each category. Use integer separated with comas.

An example of Image property using the example asset:

.. code-block:: json

    {
        "visualization_0_type": "categorical",
        "visualization_0_name": "CLASS",
        "visualization_0_bands": "class",
        "visualization_0_palette": "#042333,#b15f82,#e8fa5b",
        "visualization_0_labels": "Foo,Bar,Baz",
        "visualization_0_values": "5,200,1000"
    }

and the corresponding display:

.. figure:: ../_image/tutorials/create_asset/viz_class.png
   :alt: rgb display
   :align: center


.. _geevector:

Set EE vector visualization
===========================

By default, when adding a vector (ee.Geometry, ee.Feature, ee.FeatureCollection) layer to a :code:`SepalMap` map, it will use pre-defined styles (features without fill color and primary color in the borders), which means, that if no visualization parameters (:code:`vis_params`) are passed, it will use these.

The visualization parameters are the second argument of :code:`SepalMap().add_ee_layer(ee_object, vis_params)` (also available as :code:`addLayer`), as a dictionary. To check the available style parameters, please refer to the `ee.FeatureCollection style <https://developers.google.com/earth-engine/apidocs/ee-featurecollection-style>`_ documentation.


.. note::

   By default, the :code:`fillColor` property is set as transparent. If you'd like to use the same color as the border but with 50% of opacity, just set the value of the property as :code:`None`, just as in the example below.

.. code-block:: python

    geometry = ee.FeatureCollection(
        ee.Geometry.Polygon(
            [
                [
                    [-103.198046875, 36.866172202843465],
                    [-103.198046875, 34.655531078083534],
                    [-100.385546875, 34.655531078083534],
                    [-100.385546875, 36.866172202843465],
                ]
            ],
        )
    )

    # in a Solara app, gee_interface = get_current_gee_interface()
    map_ = sm.SepalMap(gee_interface=gee_interface)
    map_.add_ee_layer(geometry, {"color": "red", "fillColor": None})
