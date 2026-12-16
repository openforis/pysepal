Creating PySepal apps with Solara
=================================

This tutorial guides you through creating PySepal web applications using the Solara framework. You'll learn how to build interactive geospatial applications that integrate with Google Earth Engine, SEPAL's file system, and how to deploy them in containers.

Overview
--------

`Solara <https://solara.dev>`_ is a reactive web framework for Python that enables you to build web applications using familiar Python components. When combined with :code:`pysepal`, it provides a powerful platform for creating geospatial applications with:

- Seamless Google Earth Engine integration (multi-user support)
- Access to SEPAL user files and storage
- Interactive mapping capabilities
- Containerized deployment

Prerequisites
-------------

Before starting, ensure you have:

- Python 3.10 or later
- Access to a SEPAL account and connection to Google Earth Engine
- Basic knowledge of Python and web development concepts
- Familiarity with Google Earth Engine

Development Environment Setup
-----------------------------

We strongly recommend developing PySepal applications on a **Linux system** for the best compatibility and performance. The following setup will ensure you have all the necessary tools and dependencies.

Setting Up Conda Environment
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

First, create and activate a conda environment for your development:

.. code-block:: bash

    # Create a new conda environment
    conda create -n pysepal_dev python=3.12 pip jupyter -y

    # Activate the environment
    conda activate pysepal_dev

An app only needs the library, pinned to its major version:

.. code-block:: bash

    pip install "pysepal>=5,<6"

Cloning the Repository
~~~~~~~~~~~~~~~~~~~~~~

To run the demo apps and the notebooks of this tutorial, clone the repository and install it in development mode instead:

.. code-block:: bash

    git clone https://github.com/openforis/pysepal.git
    cd pysepal

    # Install in development mode (editable installation)
    pip install -e .

The clone gives you:

- the demo apps in :code:`demo_apps/` and the notebooks in :code:`notebooks/`
- the :code:`run_solara.sh` script that runs them
- the guides in :code:`docs/guides/`
- a checkout where you can change the library and contribute back


📚 Understanding Architecture
=============================

Building PySepal applications starts with internalizing that every line of your code executes in a shared, long‑lived server process that is simultaneously serving many users. There is no private desktop sandbox: multiple browser sessions will trigger the same Python module state, and any global singleton you create could accidentally leak context from one user to another.

To create PySepal applications, it's crucial to understand key concepts that enable multi-user, server-deployed applications. Applications deployed on the Solara server need to handle multiple users simultaneously, each with their own authentication and data access context.

Multi-User Challenges
---------------------

File System Access
~~~~~~~~~~~~~~~~~~

When building PySepal applications, you cannot use standard Python file operations like ``os.listdir()``, ``pathlib`` or ``open()`` on user data. In a container your application would reach the server's filesystem instead of the user's personal workspace.

``get_current_filesystem()`` returns the user's files for the current runtime. In a container it is the connection's SEPAL workspace, reached through SEPAL's user-files API with the user's session. In a SEPAL sandbox, Voila or a notebook it is the home folder. The API is small: ``list()`` to browse, ``read_bytes()`` / ``read_text()`` / ``read_json()`` to read, ``write()`` to write, ``mkdir()`` to create folders and ``local_copy()`` for readers that only open local files, each with an ``_async`` twin. Put your module's results under ``module_results/<module>``.

*To see these calls against your SEPAL workspace, check the* `User files notebook`_ *below.*

Google Earth Engine Integration
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Multi-User Authentication
^^^^^^^^^^^^^^^^^^^^^^^^^

One of the main limitations of the `standard Earth Engine API <https://github.com/google/earthengine-api>`_ is its global authentication model. When a user calls ``ee.Initialize()``, all Python contexts on that server share the same authentication. In a multi-user environment, this means all users would share a single authentication per server.

To solve this, we use the `ee-client package <https://github.com/dfguerrerom/ee-client>`_, which allows us to create individual Earth Engine clients per user. The ee-client makes POST requests directly to Google Earth Engine and returns results specific to each user's authentication context.

GEEInterface Wrapper
^^^^^^^^^^^^^^^^^^^^

The ``GEEInterface`` wrapper gives single-user and multi-user code the same API, with ee-client underneath.

In a Solara app you do not build it yourself. ``SessionManager`` builds an ``EESession.from_sepal_headers(...)`` for each connection, and ``get_current_gee_interface()`` returns the ``GEEInterface`` bound to it, so each user computes with their own credentials.

Built with no session, ``GEEInterface()`` uses your own Earth Engine credentials. That is allowed only in a single-user process: a notebook, a script, a SEPAL sandbox, or ``solara run`` with ``PYSEPAL_LOCAL_EE``. A multi-user Solara server refuses it with ``SepalSessionError``.

The interface keeps its own event loop thread for the blocking methods such as ``get_info()`` or ``get_map_id()``. In a Solara app, await the ``*_async`` variants and keep those coroutines on Solara's loop with ``solara.lab.use_task(..., prefer_threaded=False)``.

Common Operations
"""""""""""""""""

The ``GEEInterface`` supports all the essential Earth Engine operations you need for geospatial applications:

* **Value compute**: Use ``get_info()`` or ``get_info_async()`` to compute Earth Engine objects, whether they're images, feature collections, or geometries.
* **Map visualization**: Call ``get_map_id()`` to obtain map tile descriptors that you can use to display Earth Engine imagery in maps.
* **Export operations**: Launch exports of images or tables to Earth Engine assets or Google Drive, with full control over format, region, scale, and other parameters.
* **Task management**: Check whether a task is running with ``is_running()``, retrieve task details with ``get_task()``, and monitor long-running operations.
* **Progress tracking**: In a Solara app, run the ``*_async`` methods in ``solara.lab.use_task(..., prefer_threaded=False)`` and report progress with ``notifications.track(...)``.

Asynchronous vs Blocking Methods
"""""""""""""""""""""""""""""""""

* **Choose the right variant**: In Solara apps, use the async methods (``*_async``). The blocking methods are for notebooks and scripts.
* **One interface per session**: In multi-user apps, always create one ``GEEInterface`` per user session, you can use the session_manager_ helpers to do this automatically.
* **Solara event-loop rule**: If you wrap GEE work in ``solara.lab.use_task``, set ``prefer_threaded=False`` so the coroutine stays on Solara's current loop instead of hopping to a per-task thread loop.
* **Watch for deadlock warnings**: If you get a deadlock warning, you're calling a blocking method from the interface's async thread—switch to the ``*_async`` method.

*To explore GEEInterface capabilities, check the* `GEE Interface notebook`_ *below.*

GDriveInterface
~~~~~~~~~~~~~~~

The ``GDriveInterface`` works similarly but uses SEPAL's authentication for Google Drive access. Its requests are synchronous, and each user gets their own authenticated Drive interface from their SEPAL credentials, through ``get_current_drive_interface()``.

*To explore GDriveInterface capabilities, check the* `Drive Interface notebook`_ *below.*

.. _session_manager:

SessionManager: Multi-User Context Handler
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The ``SessionManager`` is a singleton class that stores sessions per user and is fundamental to the multi-user architecture. This component must be initialized in all Solara applications (as shown in the examples below) to properly set up the other services:

- Creates and manages individual sessions for each user
- Stores GEEInterface, SepalClient, and GDriveInterface instances per user session
- Ensures proper isolation between users
- Handles session cleanup and lifecycle management

In the application examples below, you'll see how to initialize the SessionManager using the ``setup_sessions()`` function within the ``@solara.lab.on_kernel_start`` decorator.

Hands-On Learning
-----------------

Before building your own application, explore the provided notebooks and demo apps.

**Example Notebooks**

Start Jupyter Lab and run these notebooks from ``pysepal/notebooks``:

.. code-block:: bash

    cd pysepal/notebooks
    jupyter lab

**User files (01_sepal_client.ipynb)**

.. _User files notebook:

- Read and write the files of your SEPAL workspace with the calls an app makes
- Understand authentication with SEPAL services
- Create the results folder under ``module_results/<module>``
- Get a local copy for readers that only open local files

**GEE Interface (02_gee_interface.ipynb)**

.. _GEE Interface notebook:

- Understand Google Earth Engine integration with proper session management
- Learn about synchronous and asynchronous Earth Engine operations
- See how to handle serialized Earth Engine objects
- Critical for any geospatial data processing applications

**Drive Interface (03_drive_interface.ipynb)**

.. _Drive Interface notebook:

- Explore Google Drive integration for file management
- Understand how to list, download, and manage files from Google Drive
- Important for applications that need cloud storage integration

.. important::
   Run these notebooks and experiment with the code before you build your own application: they show, one call at a time, the interfaces an app uses.

Running the Demo Apps
~~~~~~~~~~~~~~~~~~~~~
Create a ``.env`` file in the ``pysepal`` root directory:

.. code-block:: properties

    # Development settings
    PYSEPAL_DEV_AUTH=1
    LOCAL_SEPAL_USER=your_username
    LOCAL_SEPAL_PASSWORD=your_password
    SEPAL_HOST=sepal.io # or your custom SEPAL instance URL

If the app only uses Earth Engine, arm ``PYSEPAL_LOCAL_EE=1`` instead of the
four settings above. It runs on your own ``~/.config/earthengine/credentials``
with no SEPAL login, and therefore without a ``SepalClient``.

The repository also includes ready-to-run Solara demo apps under ``demo_apps/``:

.. code-block:: bash

    # Activate conda environment
    conda activate pysepal_dev

    # Navigate back to the main pysepal directory
    cd /path/to/pysepal

    # Make the run script executable
    chmod +x run_solara.sh

    # Test the map application demo
    ./run_solara.sh demo_apps/solara_map_app/app.py --port 8901

    # ...or open the gallery, which routes to every demo
    ./run_solara.sh demo_apps/gallery.py --port 8901

The ``run_solara.sh`` script loads the variables of your ``.env`` file, then runs ``solara run`` on the given file and port.

.. note::
   Never commit your ``.env`` file with real credentials to version control. Use environment-specific configurations and secure credential management in production.


🚀 Building PySepal Applications
================================

Now that you understand the core concepts and have tested the examples, let's build your own applications.

Basic Application Structure
---------------------------

Here's the basic structure for a Solara-based SEPAL application:

.. code-block:: python

    import solara

    from pysepal.solara import (
        setup_sessions,
        with_sepal_sessions,
        get_current_gee_interface,
        setup_theme_colors,
        setup_solara_server,
    )
    from pysepal.solara.components.inputs import FileInputComponent

    # Initializes the Solara server with optional asset locations (can be .css or .js files)
    setup_solara_server(extra_asset_locations=[])

    # Sets up session management when the application starts
    @solara.lab.on_kernel_start
    def on_kernel_start():
        """Set up sessions management for Solara applications."""
        return setup_sessions()

    @solara.component
    # Decorator that provides SEPAL session context to the app
    @with_sepal_sessions(module_name="your_module_name")
    def Page():

        # Set up SEPAL theme colors
        setup_theme_colors()

        # Get SEPAL interfaces (from any component below the decorated Page)
        gee_interface = get_current_gee_interface()

        # Your application content here
        solara.Markdown("# Welcome to Your SEPAL Application")

        # Browses the user's files: the SEPAL workspace in a container
        FileInputComponent()


To run the application, use the provided ``run_solara.sh`` script as shown in the previous section, providing the path to your application file. If everything is set up correctly, your application should launch in the browser and the file input should show the files from your SEPAL workspace.

Map-Based Applications
----------------------

For map based applications, :code:`pysepal` provides the MapApp component that creates a map-based interface.


Complete Map Application Example
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The full worked example lives at
``demo_apps/solara_map_app/app.py``. It wires an ``AoiView``,
async processing with progress notifications, layer management, a floating map
legend and the export dialog into one ``MapApp`` shell — read it alongside this
section rather than copying the skeleton below.

``MapApp`` takes the map, the drawer steps and the right panel:

.. code-block:: python

    from pysepal.mapping import SepalMap
    from pysepal.solara.components.map_app import MapApp
    from pysepal.solara import get_current_gee_interface, get_current_theme_state

    @solara.component
    @with_sepal_sessions(module_name="your_map_module")
    def Page():
        setup_theme_colors()

        gee_interface = get_current_gee_interface()
        theme_state = get_current_theme_state()

        # Memoized: a new map on every render would drop its layers
        map_ = solara.use_memo(
            lambda: SepalMap(gee_interface=gee_interface, fullscreen=True, theme_state=theme_state),
            [id(gee_interface)],
        )

        # Drawer entries. `display` is "step" (inline) or "dialog" (modal).
        steps_data = [
            {
                "id": 1,
                "name": "AOI Selection",
                "icon": "mdi-map-marker-check",
                "display": "step",
                "content": [aoi_view],
            },
        ]

        # Collapsible panel on the right, one dict per section.
        right_panel_config = {
            "title": "Results",
            "icon": "mdi-image-filter-hdr",
            "width": 400,
        }
        right_panel_content = [
            {
                "title": "Layer Controls",
                "icon": "mdi-layers",
                "content": [btn_add, btn_remove],
            },
        ]

        MapApp(
            app_title="Your Map Application",
            app_icon="mdi-map",
            main_map=[map_],
            steps_data=steps_data,
            right_panel_config=right_panel_config,
            right_panel_content=right_panel_content,
            right_panel_open=True,
            theme_state=theme_state,
            dialog_width=750,
        )

Both ``content`` lists accept ipyvuetify widgets and Solara elements, so modern
``@solara.component`` tiles can be passed straight through.

.. note::
   Keep user feedback in the notification system rather than in
   ``solara.Info`` / ``solara.Warning`` blocks inside a panel: anything
   transient belongs in a toast or a tracked task. See
   ``docs/guides/solara-notifications.md``. A panel or a section can also take a
   ``description``. It is optional: add one only when the user needs the text
   to use the tools.

If everything is set up correctly, your map application should launch successfully. Here is the map demo in both themes:

.. image:: ../_image/readme-map-app-ndvi.jpg
    :alt: Sentinel-2 NDVI in the map demo, light and dark theme
    :align: center



MapApp Component Features
~~~~~~~~~~~~~~~~~~~~~~~~~

The MapApp component provides:

- **Step-based Workflow**: Organize your UI into logical steps
- **Dialog Support**: Pop-up dialogs for detailed interactions
- **Right Panel**: Collapsible panel for results and controls
- **Theme Integration**: Automatic theme switching support


Containerization and Deployment
-------------------------------

SEPAL applications are deployed using Docker containers. Here's the complete deployment setup.

The app's ``requirements.txt`` pins :code:`pysepal` to its major version, ``pysepal>=5,<6``. pysepal 5 brings ipyvuetify 3 with it, and a Solara app ships its own frontend, so it runs whatever the SEPAL server has installed.

Docker Configuration
~~~~~~~~~~~~~~~~~~~~

**Dockerfile**:

.. code-block:: dockerfile

    FROM mambaorg/micromamba:latest

    LABEL org.opencontainers.image.source="https://github.com/sepal-contrib/your-app"

    WORKDIR /usr/local/lib/your_app

    USER root
    RUN apt-get update && apt-get install -y \
        nano curl neovim supervisor netcat-openbsd net-tools git \
        && apt-get clean \
        && rm -rf /var/lib/apt/lists/* \
        && rm -rf /tmp/* \
        && rm -rf /var/tmp/*

    COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

    USER $MAMBA_USER

    COPY requirements.txt /home/$MAMBA_USER/requirements.txt
    RUN micromamba create -n your_app python=3.10 pip -c conda-forge -y && \
        micromamba activate your_app && \
        pip install -r /home/$MAMBA_USER/requirements.txt

    COPY . /usr/local/lib/your_app

    USER root
    RUN chown -R $MAMBA_USER:$MAMBA_USER /usr/local/lib/your_app

    USER $MAMBA_USER

    EXPOSE 8765

    CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]

**docker-compose.yml**:

.. code-block:: yaml

    services:
      your_app:
        build:
          dockerfile: ./Dockerfile
          args:
            - GIT_COMMIT=${GIT_COMMIT:-""}
        image: "your-org/your_app"
        container_name: your_app
        volumes:
          - "${EE_CREDENTIALS_PATH:-${HOME}/.config/earthengine/credentials}:/root/.config/earthengine/credentials"
        environment:
          SEPAL_HOST: "${SEPAL_HOST}"
          FORWARDED_ALLOW_IPS: "*"
          SOLARA_THEME_SHOW_BANNER: "False"
          PYSEPAL_DEV_AUTH: "${PYSEPAL_DEV_AUTH:-0}"
          PYSEPAL_LOCAL_EE: "${PYSEPAL_LOCAL_EE:-0}"
          LOCAL_SEPAL_USER: "${LOCAL_SEPAL_USER:-}"
          LOCAL_SEPAL_PASSWORD: "${LOCAL_SEPAL_PASSWORD:-}"
        healthcheck:
          test: ["CMD", "nc", "-z", "localhost", "8765"]
          timeout: 60s
          interval: 1s
          retries: 60
        networks:
          - sepal
        restart: always
        labels:
          org.opencontainers.image.source: https://github.com/your-org/your_app

    networks:
      sepal:
        external: true


Key Configuration Notes:

- **Port 8765**: Standard port for Solara applications in SEPAL. Ports must be unique per application and should be consecutive (8765, 8766, 8767, etc.)
- **Health Check**: Ensures the container is running properly
- **Environment Variables**: Configure SEPAL host and authentication
- **Network**: Uses external SEPAL network for communication

Application Registration
------------------------

Once your application is containerized, register it in SEPAL's application file `apps.json`.

Registering Your App in SEPAL
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Add an entry to the ``apps.json`` file:

.. code-block:: json

    {
      "id": "your_app_id",
      "label": "Your Application Name",
      "path": "/api/app-launcher/your_app_id",
      "endpoint": "docker",
      "tags": ["ANALYSIS", "MAPPING"],
      "pinned": false,
      "googleAccountRequired": true,
      "logoRef": "sepal.png",
      "author": "Your Name/Organization",
      "description": "Detailed description of what your application does",
      "tagline": "Short tagline describing your app",
      "projectLink": "https://github.com/your-org/your-app",
      "repository": "https://github.com/your-org/your-app",
      "port": 8765,
      "branch": "main"
    }

Conclusion
----------

This tutorial covered the complete workflow for creating PySepal applications with Solara, from basic authentication to full deployment. The combination of :code:`pysepal` components, Solara's reactive framework, and proper containerization provides a powerful platform for building professional geospatial applications.

Key takeaways:

- Use SEPAL's session management system for authentication
- Leverage pre-built components for common functionality
- Structure your application with the MapApp component for map-based interfaces
- Use Docker for deployment
- Register your application properly in SEPAL's catalog

For more information and examples, read the guides in `docs/guides <https://github.com/openforis/pysepal/tree/main/docs/guides>`__ and the apps in `demo_apps <https://github.com/openforis/pysepal/tree/main/demo_apps>`__.

Happy coding!
