Deploy on SEPAL
===============

Your module works and you want every SEPAL user to reach it. SEPAL runs two kinds of apps:

- A **Voila app** in SEPAL's app catalog. SEPAL builds a virtual environment (:code:`venv`) for it from the module's :code:`requirements.txt` and opens its :code:`ui.ipynb`. This page covers it.
- A **Solara app** in its own container, behind SEPAL's app launcher. The :doc:`Solara tutorial <solara>` covers its deployment.

All the modules in `<https://github.com/sepal-contrib>`__ are deployed on SEPAL. Their documentation is listed in the `SEPAL docs <https://docs.sepal.io/en/latest/modules/index.html>`__.

Check your dependencies
-----------------------

A library you installed in your own SEPAL session with :code:`pip install --user` is invisible to other users. SEPAL installs your app's libraries in the app's own venv, from the :code:`requirements.txt` at the root of the module, so every library the app imports must be listed there.

Pin :code:`pysepal` to its major version:

.. code-block:: text

    pysepal>=5,<6

pysepal 5 brings ipyvuetify 3 with it. SEPAL's Voila loads the widget frontend from the app's own venv, so the app renders with the ipyvuetify version it installed, whatever the server runs.

Fill the requirements
^^^^^^^^^^^^^^^^^^^^^

The :code:`module_deploy` command writes the libraries your code imports into :code:`requirements.txt`, under a :code:`# custom libs` line:

.. code-block:: console

    $ cd <my_module_path>
    $ module_deploy

It finds the imports with :code:`pipreqs`, drops the libraries that :code:`pysepal` already brings (such as :code:`earthengine-api`), and pins :code:`pysepal` to the version installed where you ran it. The tool does not cover every case: read the file before you push it.

.. note::

    To install a library straight from a repository, use the git syntax:

    .. code-block:: text

        git+https://github.com/<profile>/<repository>.git#egg=<library>

Test the environment
^^^^^^^^^^^^^^^^^^^^

The :code:`module_venv` command builds the same venv in your SEPAL session, adds it to the Jupyter kernels and sets it as the kernel of :code:`ui.ipynb`:

.. code-block:: console

    $ cd <my_module_path>
    $ module_venv

Open :code:`ui.ipynb` with this kernel to see the app as SEPAL will run it.

.. tip::

    List the kernels with:

    .. code-block:: console

        jupyter kernelspec list

    Once you are done, remove the test kernel with:

    .. code-block:: console

        jupyter kernelspec uninstall <kernel_name>

Add documentation
-----------------

Your module needs documentation for other SEPAL users. It is linked from the official SEPAL documentation, so it follows a few rules:

- Use only 1 page to describe the full process.
- Use reStructuredText (a cheat sheet is `here <https://docutils.sourceforge.io/docs/user/rst/quickref.html#section-structure>`__).
- Use absolute links for external content.

Create a release branch
-----------------------

The SEPAL :code:`prod` environment follows the :code:`release` branch of your repository, so create one.
The SEPAL :code:`test` environment follows the :code:`master` branch.

.. warning::

    Once published, every push to :code:`release` reaches :code:`prod`. Keep developing in :code:`master` and merge into :code:`release` only when everything is ready. Your beta testers keep using :code:`master` through the :code:`test` environment.

Open an issue on the SEPAL repository
-------------------------------------

Open an issue on the SEPAL `issue tracker <https://github.com/openforis/sepal/issues>`__ with the :code:`new module` template.

You'll be asked for:

- the name of the repository;
- the name of the app to display in the dashboard;
- a one-line description of the module.

Our maintainers review the request and may ask for changes before they add it.

Add the documentation to sepal-doc
----------------------------------

Once your module is on SEPAL, add its documentation page to the `SEPAL documentation <https://github.com/openforis/sepal-doc>`__ with a pull request, following the steps described `here <https://docs.sepal.io/en/latest/team/contribute.html#new-modules>`__.

When the page is published, point the app at it. A :code:`MapApp` shows the links in its drawer:

.. code-block:: python

    MapApp(
        ...,
        repo_url="https://github.com/<profile>/<repository>",  # source code and bug report
        docs_url="https://docs.sepal.io/en/latest/modules/dwn/<module_name>.html",
    )
