Contributing guidelines
=======================

.. warning::

    Remember that if you create modifications that alter the lib standard functioning It will break the applications that use it on the SEPAL app dashboard.

After forking the project, run the following command to start developing:

.. code-block:: console

    $ git clone https://github.com/<github id>/pysepal.git
    $ cd pysepal
    $ pip install -e .[dev]

.. warning::

    ``setuptool`` > 60 has changed its editable installation process. If your environment is not supporting it (e.g. SEPAL) use the following line instead:

        .. code-block:: console

            $ pip install -e .[dev] --config-settings editable_mode=compat

.. danger::

    :code:`pre-commits` are installed in edit mode. Every commit that does not respect the conventional commits framework will be refused.
    you can read this `documentation <https://www.conventionalcommits.org/en/v1.0.0/>`_ to learn more about them and we highly recommend to use the :code:`commitizen` lib to create your commits: `<https://commitizen-tools.github.io/commitizen>`_.

Participate to translation
--------------------------

The tool is currently translated in the following languages:

.. csv-table::

    English, Français, Español

You can contribute to the translation effort on our `crowdin project <https://crowdin.com/project/sepal-ui/>`__. Contributors can suggest new languages and new translation. The admin will review this modification as fast as possible. If nobody in the core team master the suggested language, we'll be force to trust you !


Develop within the project
--------------------------

Since 2020-08-14, this repository follows these `development guidelines <https://nvie.com/posts/a-successful-git-branching-model/>`_. The git flow is thus the following:

.. figure:: https://raw.githubusercontent.com/openforis/pysepal/main/docs/source/_image/branching_system.png
    :alt: the Git branching model

    The git branching model

Please consider using the :code:`--no-ff` option when merging to keep the repository consistent with PR.

In the project to adapt to :code:`JupyterLab` IntelSense, we decided to explicitly write the ``return`` statement for every function.

When a new function or class is created please use the `Deprecated <https://pypi.org/project/Deprecated/>`__ lib to specify that the feature is new in the documentation.

.. code-block:: python

    from deprecated.sphinx import deprecated
    from deprecated.sphinx import versionadded
    from deprecated.sphinx import versionchanged


    @versionadded(version='1.0', reason="This function is new")
    def function_one():
        '''This is the function one'''


    @versionchanged(version='1.0', reason="This function is modified")
    def function_two():
        '''This is the function two'''


    @deprecated(version='1.0', reason="This function will be removed soon")
    def function_three():
        '''This is the function three'''

How to commit
-------------

In this repository we use the Conventional Commits specification.
The Conventional Commits specification is a lightweight convention on top of commit messages. It provides an easy set of rules for creating an explicit commit history; which makes it easier to write automated tools on top of. This convention dovetails with SemVer, by describing the features, fixes, and breaking changes made in commit messages.

You can learn more about Conventional Commits following this `link <https://www.conventionalcommits.org/en/v1.0.0/>`_

What can I push and where
-------------------------

Our branching system embed some rules to avoid crash of the production environment. If you want to contribute to this framework, here are some basic rules that we try our best to follow:

-   the modification you offer is solving a critical bug in prod : **PR in main**
-   the modification you propose solve the following issues : test, documentation, typo, quality, refactoring, translation **PR in main**
-   the modification you propose is a new feature : open an issue to discuss with the maintainers and then **PR to main**

the maintainers will try their best to use PR for new features, to help the community follow the development, for other modification they will simply push to the appropriate branch.

Setup :code:`nox`
-----------------

To start, install :code:`nox`:

.. code-block:: console

    $ pip install nox

You can call :code:`nox` from the command line in order to perform common actions that are needed in building. :code:`nox` operates with isolated environments, so each action has its own packages installed in a local directory (*.nox*). For common development actions, you’ll simply need to use nox and won’t need to set up any other packages.

Running tests
-------------

The test suite is split into two lanes so that day-to-day development doesn't touch Earth Engine:

.. code-block:: console

    $ nox -s test          # fast lane: unit tests only, no GEE calls
    $ nox -s test_gee      # smoke lane: GEE-backed tests only (needs credentials)

The fast lane is the default and is what you should run locally while iterating. It applies the pytest filter ``-m 'not gee'`` (configured in :code:`pyproject.toml`) and deselects every test marked :code:`@pytest.mark.gee`. No GEE network calls, no asset creation, no credentials required.

The GEE lane runs the smoke tests against a real Earth Engine session. It is invoked explicitly when you're working on GEE-dependent code, before opening a PR that touches that code, or when the CI :code:`test_gee` job flags a regression.

.. tip::

    Posargs after :code:`--` are forwarded to pytest as paths/flags, not as session modifiers:

    .. code-block:: console

        $ nox -s test -- tests/test_mapping       # narrow to one directory
        $ nox -s test -- -k "test_init"           # pytest keyword filter
        $ nox -s test -- -x -vv                   # stop on first failure, verbose
        $ nox -s test -- --lf                     # rerun only last-failed tests
        $ nox -s test -- --ff                     # failed-first: run failures, then the rest

    Note that pytest's flags use double-dash (:code:`--lf`, not :code:`-lf`) — a single dash parses as :code:`-l -f`.

Marking a new GEE-dependent test
--------------------------------

Any test that hits real Earth Engine — directly or through a fixture like :code:`gee_dir` or :code:`fake_asset` (see :code:`tests/conftest.py`) — must carry two decorators:

.. code-block:: python

    @pytest.mark.gee
    @pytest.mark.skipif(not ee.data.is_initialized(), reason="GEE is not set")
    def test_something_with_gee(gee_dir: Path) -> None:
        ...

:code:`@pytest.mark.gee` gates the test out of the fast lane. :code:`@pytest.mark.skipif` is a secondary safety net so the test skips cleanly if someone runs :code:`nox -s test_gee` without credentials, instead of erroring.

Cleaning up stale GEE assets
----------------------------

Session fixtures create temporary assets under :code:`projects/<project>/assets/pysepal-tests/sepal-ui-<uuid>/`. Three cleanup layers protect against leaks:

- **L1 — fixture teardown**: deletes the session folder on normal pytest exit.
- **L2 — atexit hook**: deletes the session folder even if pytest is interrupted (Ctrl-C, crash).
- **L3 — janitor**: a manual sweep for orphans that slipped past L1 and L2.

To run the janitor:

.. code-block:: console

    $ nox -s clean_gee_assets                    # dry-run, default 24h age filter
    $ nox -s clean_gee_assets -- --yes           # actually delete
    $ nox -s clean_gee_assets -- --max-age=7d    # tune age gate (h or d)
    $ nox -s clean_gee_assets -- --max-age=0 --yes  # purge everything (no age gate)

The janitor only touches folders directly under :code:`pysepal-tests/`. It never touches assets at the project root or in any other directory. The 24h default age filter protects a parallel running test session from having its assets deleted mid-test.

Setup :code:`pre-commit`
------------------------

pre-commit allows us to run several checks on the codebase every time a new Git commit is made. This ensures standards and basic quality control for our code.

Install pre-commit with the following command:

.. code-block:: console

    $ pip install pre-commit

then navigate to this repository’s folder and activate it like so:

.. code-block:: console

    $ pre-commit install

This will install the necessary dependencies to run :code:`pre-commit` every time you make a commit with Git.

.. note::

    Your pre-commit dependencies will be installed in the environment from which you’re calling :code:`pre-commit`, :code:`nox`, etc. They will not be installed in the isolated environments used by :code:`nox`.

Create a new release
--------------------

.. danger::

    for maintainers only

 .. warning::

     You need to use the :code:`commitizen` lib to create your release: `<https://commitizen-tools.github.io/commitizen>`_

In the files change the version number by running commitizen `bump`:

.. code-block:: console

    cz bump

It should modify for you the version number in every file listed under :code:`version_files` in the :code:`[tool.commitizen]` table of :code:`pyproject.toml` (:code:`pyproject.toml`, :code:`pysepal/__init__.py`, the plugin manifests and the skills) according to semantic versioning thanks to the conventional commit that we use in the lib.

It will also update the :code:`CHANGELOG.md` file with the latest commits, sorted by categories if you run the following code, using the version bumped in the previous commit.

.. danger::

    As long as https://github.com/commitizen-tools/commitizen/issues/463 remains open, the version names of this repository won't work with the commitizen lib and the changelog won't be updated. As a maintainer you need to clone the project and follow the instruction from https://github.com/commitizen-tools/commitizen/issues/463#issuecomment-1191653690.

Then push the current :code:`main` branch to the :code:`release` branch. You can now create a new tag with your new version number. use the :code:`tag_format` of the :code:`[tool.commitizen]` table in :code:`pyproject.toml`: :code:`v$major.$minor.$patch$prerelease`, e.g. :code:`v5.0.0`.

.. warning::

    The target branch of the new release is :code:`release` not :code:`main`.

The CI should take everything in control from here and execute the :code:`Upload Python Package` GitHub Action that is publishing the new version on `PyPi <https://pypi.org/project/pysepal/>`_.

Apps are not affected by a release: each one pins its own :code:`pysepal`. SEPAL's sandbox also installs a pinned :code:`pysepal` for notebooks opened in JupyterLab, which render widgets with the server's own frontend. Do not move that pin to pysepal 5 until SEPAL's JupyterLab server runs ipyvuetify 3: before that, pysepal 5 widgets do not render there.

ENV for Planet components
-------------------------

Sometimes is useful to create environmental variables to store some data that your workflows will receive (i.e. component testing). For example, to perform the local tests of the :code:`planetapi` sepal module, the :code:`PLANET_API_KEY` and :code:`PLANET_API_CREDENTIALS` env vars are required, even though they are also skippable.

To store a variable in your local session, just type :code:`export=` followed by the var value.

.. code-block:: console

    $ export PLANET_API_KEY="neverending_resourcesapi"

.. tip::

    In SEPAL this variable will expire every time you start a new session, to create it every session and make it live longer, go to your :code:`home` folder and save the previous line in the :code:`.bash_profile` file.

    .. code-block:: console

        $ vim .bash_profile

The current environmental keys and its structure is the following:

-   ``PLANET_API_CREDENTIALS='{"username": "user@neim.com", "password": "secure"}'``
-   ``PLANET_API_KEY="string_planet_api_key"``

ENV for GEE component
---------------------

The GEE lane (:code:`nox -s test_gee`) needs your own Earth Engine credentials.

In a local development environment you can fully rely on your own GEE account. simply make sure to run at least once the authentication process from a terminal:

.. code-block:: console

    $ earthengine authenticate

In a distant environment (such as GitHub Actions) it is compulsory to use a environment variable to link your earthengine account. First, find the Earth Engine credentials file on your computer.

.. code-block::

    Windows: C:\Users\USERNAME\.config\earthengine\credentials
    Linux: /home/USERNAME/.config/earthengine/credentials
    MacOS: /Users/USERNAME/.config/earthengine/credentials

Open the credentials file and copy its content. On the **GitHub Actions** page, create a new **secret** with the name ``EARTHENGINE_TOKEN``, and the value of the copied content.

Build the API documentation files
---------------------------------

We are using :code:`api-doc` to build the documentation of the lib so if you want to see the API related documentation in your local build you need to run the following lines from the :code:`pysepal` folder:

.. code-block:: console

    sphinx-apidoc --force --module-first --templatedir=docs/source/_templates/apidoc -o docs/source/modules

You can then build the documentation, it will automatically call :code:`autodoc` and :code:`autosummary` during the process.


Test the workflows locally
--------------------------

Test your locally your workflows using `Act <https://github.com/nektos/act>`_.

To pass your secrets to the workflows, create a `secrets.env` file and store the secrets of your custom workflow, for example:

.. code-block:: console

    EARTHENGINE_TOKEN=""
    PLANET_API_CREDENTIALS=""
    PLANET_API_KEY=""
    FIRMS_API_KEY=""
    EARTHENGINE_SERVICE_ACCOUNT=""

Then run the following command:

.. code-block:: console

    $ gh act --secret-file $ENV_FILE --workflows .github/workflows/unit.yml

You can change the workflow file to test the one you want, if you are only interested in testing some specific jobs, you can use the `--job` flag.

