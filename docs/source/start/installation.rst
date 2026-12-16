Installation
============

.. note::

   `sepal-ui` has been renamed to `pysepal`. pysepal 4.0 removed the ``sepal_ui``
   compatibility package: ``import sepal_ui`` no longer works, use ``import pysepal``.

.. note::

   An app declares the :code:`pysepal` version it needs in its own environment. Do not
   rely on the version that comes with a SEPAL sandbox: it may be an older major.

Stable release
--------------

Use pip to install from `Pypi <https://pypi.org/project/pysepal/>`_. Pin the major
version, so a future major release does not reach the app before you move it:

.. code-block:: bash

   pip install "pysepal>=5,<6"

pysepal 5 brings ipyvuetify 3 with it.

From source
-----------

The source of pysepal can be installed from the `GitHub repo <https://github.com/openforis/pysepal>`_:

.. code-block:: bash

   python -m pip install git+https://github.com/openforis/pysepal.git#egg=pysepal

For local development
---------------------

.. code-block:: bash

   git clone https://github.com/openforis/pysepal.git
   cd pysepal/
   pip install -e .
