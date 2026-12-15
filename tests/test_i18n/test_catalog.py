"""Binding a catalogue: locale fallback, plurals, formatting and strictness."""

import json
import logging

import pytest

from pysepal.i18n import catalog
from pysepal.i18n.errors import CatalogError, MessageFormatError, MissingMessageError

LAYOUT = {
    "en": {
        "app": {
            "app": {"title": "Spatial Risk", "sub": "Untranslated"},
            "hello": "Hi {name}",
            "literal": "The key is {key}",
            "chips": {"models": {"one": "1 model", "other": "{count} models"}},
            "plain": "seen {count} times",
        }
    },
    "fr": {"app": {"app": {"title": "Risque spatial"}}},
    "pt-BR": {"app": {"app": {"title": "Risco espacial"}}},
}


def test_english_resolves(build_catalog):
    messages = catalog(build_catalog(LAYOUT))
    assert messages._resolve("en", "app.title") == "Spatial Risk"


@pytest.mark.parametrize(
    "target",
    [
        "Bonjour {name:d}",
        "Bonjour {name.missing}",
        "Bonjour {name[0]}",
        "Bonjour {name!r}",
    ],
)
def test_translations_cannot_change_how_arguments_are_accessed(build_catalog, target):
    messages = catalog(
        build_catalog(
            {
                "en": {"app": {"hello": "Hello {name}"}},
                "fr": {"app": {"hello": target}},
            }
        )
    )
    assert messages._resolve("fr", "hello", name="Ana") == "Hello Ana"
    assert [(p.code, p.key) for p in messages.check()] == [("malformed_template", "hello")]


@pytest.mark.parametrize(
    "template",
    ["Hello {name:d}", "Hello {name.missing}", "Hello {name[0]}", "Hello {name!r}"],
)
def test_english_rejects_non_named_only_templates(build_catalog, template):
    with pytest.raises(CatalogError):
        catalog(build_catalog({"en": {"app": {"hello": template}}}))


def test_a_target_locale_resolves(build_catalog):
    messages = catalog(build_catalog(LAYOUT))
    assert messages._resolve("fr", "app.title") == "Risque spatial"


def test_an_untranslated_key_falls_back_to_english(build_catalog):
    messages = catalog(build_catalog(LAYOUT))
    assert messages._resolve("fr", "app.sub") == "Untranslated"


def test_an_unshipped_locale_falls_back_to_english(build_catalog):
    messages = catalog(build_catalog(LAYOUT))
    assert messages._resolve("de", "app.title") == "Spatial Risk"


def test_a_bare_primary_subtag_matches_a_shipped_variant(build_catalog):
    messages = catalog(build_catalog(LAYOUT))
    assert messages._resolve("pt", "app.title") == "Risco espacial"


def test_placeholders_are_formatted(build_catalog):
    messages = catalog(build_catalog(LAYOUT))
    assert messages._resolve("en", "hello", name="Ana") == "Hi Ana"


def test_key_is_positional_only_so_a_message_may_carry_a_key_placeholder(build_catalog):
    messages = catalog(build_catalog(LAYOUT))
    assert messages._resolve("en", "literal", key="AOI") == "The key is AOI"


@pytest.mark.parametrize(("count", "expected"), [(1, "1 model"), (0, "0 models"), (7, "7 models")])
def test_count_selects_a_plural_form(build_catalog, count, expected):
    messages = catalog(build_catalog(LAYOUT))
    assert messages._resolve("en", "chips.models", count=count) == expected


def test_count_on_an_ordinary_key_is_just_a_placeholder(build_catalog):
    messages = catalog(build_catalog(LAYOUT))
    assert messages._resolve("en", "plain", count=3) == "seen 3 times"


def test_plural_identity_comes_from_english_only(build_catalog):
    """A target translating one form must not change whether a key is plural."""
    folder = build_catalog(
        {
            "en": {"a": {"chips": {"models": {"one": "1 model", "other": "{count} models"}}}},
            "fr": {"a": {"chips": {"models": {"other": "{count} modeles"}}}},
        }
    )
    messages = catalog(folder)
    assert messages._resolve("fr", "chips.models", count=1) == "1 model"
    assert messages._resolve("fr", "chips.models", count=4) == "4 modeles"


def test_a_missing_key_raises_by_default(build_catalog):
    messages = catalog(build_catalog(LAYOUT))
    with pytest.raises(MissingMessageError, match=r"app\.nothing"):
        messages._resolve("en", "app.nothing")


def test_english_is_authoritative_even_when_the_target_has_the_key(build_catalog):
    folder = build_catalog({"en": {"a": {"t": "T"}}, "fr": {"a": {"t": "F", "ghost": "G"}}})
    with pytest.raises(MissingMessageError, match="ghost"):
        catalog(folder)._resolve("fr", "ghost")


def test_a_non_strict_catalogue_renders_a_marker_and_warns_once(build_catalog, caplog):
    messages = catalog(build_catalog(LAYOUT), strict=False)
    with caplog.at_level(logging.WARNING, logger="sepalui.i18n"):
        assert messages._resolve("en", "app.nothing") == "⟦app.nothing⟧"
        assert messages._resolve("en", "app.nothing") == "⟦app.nothing⟧"
    warnings = [record for record in caplog.records if record.name == "sepalui.i18n"]
    assert len(warnings) == 1


def test_a_non_strict_catalogue_still_raises_on_a_formatting_error(build_catalog):
    messages = catalog(build_catalog(LAYOUT), strict=False)
    with pytest.raises(MessageFormatError, match="hello"):
        messages._resolve("en", "hello")


def test_strict_and_non_strict_facades_are_isolated(build_catalog):
    folder = build_catalog(LAYOUT)
    lenient = catalog(folder, strict=False)
    strict = catalog(folder)
    assert lenient._resolve("en", "app.nothing").startswith("⟦")
    with pytest.raises(MissingMessageError):
        strict._resolve("en", "app.nothing")


def test_isolation_holds_in_the_other_construction_order(build_catalog):
    folder = build_catalog(LAYOUT)
    strict = catalog(folder)
    lenient = catalog(folder, strict=False)
    with pytest.raises(MissingMessageError):
        strict._resolve("en", "app.nothing")
    assert lenient._resolve("en", "app.nothing").startswith("⟦")


def test_one_facade_per_path_and_strictness(build_catalog):
    folder = build_catalog(LAYOUT)
    assert catalog(folder) is catalog(folder)
    assert catalog(folder) is not catalog(folder, strict=False)


def _rewrite(folder, code, document):
    (folder / code / "app.json").write_text(json.dumps(document))


# Solara's dev reload re-imports the application's message module, so it binds
# again, but it does not reload pysepal: the caches outlive the edit.
@pytest.mark.parametrize("strict", [True, False])
def test_binding_again_after_an_edit_reads_the_new_messages(build_catalog, strict):
    folder = build_catalog(LAYOUT)
    catalog(folder, strict=strict)
    _rewrite(folder, "en", {**LAYOUT["en"]["app"], "added": "New"})
    assert catalog(folder, strict=strict)._resolve("en", "added") == "New"


def test_binding_again_after_a_translation_edit_reads_it(build_catalog):
    folder = build_catalog(LAYOUT)
    assert catalog(folder)._resolve("fr", "app.title") == "Risque spatial"
    _rewrite(folder, "fr", {"app": {"title": "Risque spatial, revu"}})
    assert catalog(folder)._resolve("fr", "app.title") == "Risque spatial, revu"


def test_binding_again_after_adding_a_locale_offers_it(build_catalog):
    folder = build_catalog(LAYOUT)
    catalog(folder)
    (folder / "es").mkdir()
    _rewrite(folder, "es", {"app": {"title": "Riesgo espacial"}})
    assert catalog(folder).available_locales() == ("en", "es", "fr", "pt-BR")


def test_a_lookup_never_reads_the_disk_again(build_catalog):
    folder = build_catalog(LAYOUT)
    messages = catalog(folder)
    _rewrite(folder, "en", {**LAYOUT["en"]["app"], "app": {"title": "Edited"}})
    assert messages._resolve("en", "app.title") == "Spatial Risk"


def test_both_facades_share_the_parsed_data(build_catalog):
    import pysepal.i18n.binding as binding

    folder = build_catalog(LAYOUT)
    catalog(folder)._resolve("fr", "app.title")
    parsed_after_strict = dict(binding._PARSED)
    catalog(folder, strict=False)._resolve("fr", "app.title")
    assert dict(binding._PARSED) == parsed_after_strict


def test_resolving_english_does_not_populate_the_composite_cache(build_catalog):
    """English laid over itself is always English; the merge and its cache entry are redundant."""
    import pysepal.i18n.binding as binding

    folder = build_catalog(LAYOUT)
    messages = catalog(folder)
    assert messages._resolve("en", "app.title") == "Spatial Risk"
    assert (folder.resolve(), "en") not in binding._COMPOSITE


def test_available_locales_puts_english_first(build_catalog):
    assert catalog(build_catalog(LAYOUT)).available_locales() == ("en", "fr", "pt-BR")


def test_check_aggregates_every_shipped_locale_in_deterministic_order(build_catalog):
    problems = catalog(build_catalog(LAYOUT)).check()
    assert tuple((problem.code, problem.locale, problem.key) for problem in problems) == (
        ("missing_key", "fr", "app.sub"),
        ("missing_key", "fr", "chips.models.many"),
        ("missing_key", "fr", "chips.models.one"),
        ("missing_key", "fr", "chips.models.other"),
        ("missing_key", "fr", "hello"),
        ("missing_key", "fr", "literal"),
        ("missing_key", "fr", "plain"),
        ("missing_key", "pt-BR", "app.sub"),
        ("missing_key", "pt-BR", "chips.models.many"),
        ("missing_key", "pt-BR", "chips.models.one"),
        ("missing_key", "pt-BR", "chips.models.other"),
        ("missing_key", "pt-BR", "hello"),
        ("missing_key", "pt-BR", "literal"),
        ("missing_key", "pt-BR", "plain"),
    )


def test_check_sorts_across_locales_not_just_within_them(build_catalog):
    """A fixture where sort order and discovery order agree would prove nothing.

    Every code here is already ``missing_key`` and locales are pre-sorted by
    discovery in a case like that, so deleting ``check()``'s ``sorted()`` call
    would not fail it. ``extra_key`` sorting before ``missing_key`` here, against
    ``ar-SA`` (discovered first) losing to ``fr`` (discovered second), is what a
    naive per-locale concatenation gets wrong instead.
    """
    folder = build_catalog(
        {
            "en": {"a": {"a": "A", "b": "B"}},
            "ar-SA": {"a": {"a": "A-ar"}},
            "fr": {"a": {"a": "A-fr", "b": "B-fr", "z": "Z"}},
        }
    )
    problems = catalog(folder).check()
    assert tuple((problem.code, problem.locale, problem.key) for problem in problems) == (
        ("extra_key", "fr", "z"),
        ("missing_key", "ar-SA", "b"),
    )


def test_check_reports_an_unreadable_locale_and_still_reports_the_others(build_catalog):
    """A broken 'fr' file must not swallow 'pt-BR's own, unrelated problem."""
    folder = build_catalog(
        {
            "en": {"a": {"t": "T", "sub": "S"}},
            "fr": {},
            "pt-BR": {"a": {"t": "PT"}},
        }
    )
    (folder / "fr" / "broken.json").write_text("{not json")
    problems = catalog(folder).check()
    assert tuple((problem.code, problem.locale, problem.key) for problem in problems) == (
        ("missing_key", "pt-BR", "sub"),
        ("unreadable_locale", "fr", ""),
    )
    detail = next(problem.detail for problem in problems if problem.code == "unreadable_locale")
    assert "broken.json" in detail


def test_a_render_in_an_unreadable_locale_falls_back_to_english(build_catalog):
    folder = build_catalog({"en": {"a": {"t": "Hello"}}, "fr": {}})
    (folder / "fr" / "broken.json").write_text("{not json")
    assert catalog(folder)._resolve("fr", "t") == "Hello"


def test_an_unreadable_locale_warns_once(build_catalog, caplog):
    folder = build_catalog({"en": {"a": {"t": "Hello"}}, "fr": {}})
    (folder / "fr" / "broken.json").write_text("{not json")
    messages = catalog(folder)
    with caplog.at_level(logging.WARNING, logger="sepalui.i18n"):
        assert messages._resolve("fr", "t") == "Hello"
        assert messages._resolve("fr", "t") == "Hello"
    warnings = [record for record in caplog.records if record.name == "sepalui.i18n"]
    assert len(warnings) == 1
    assert "'fr'" in warnings[0].getMessage()


def test_a_non_utf8_locale_file_is_reported_and_falls_back_to_english(build_catalog):
    """UnicodeDecodeError must be caught exactly like a JSON syntax error already is.

    JSON is UTF-8 by specification, so a file saved in another encoding is a
    load failure like any other -- not a crash that bypasses check() and
    _messages_for()'s CatalogError handling.
    """
    folder = build_catalog({"en": {"a": {"t": "Hello"}}, "fr": {}})
    (folder / "fr" / "cafe.json").write_bytes(
        json.dumps({"t": "Café"}, ensure_ascii=False).encode("latin-1")
    )
    messages = catalog(folder)
    problems = messages.check()
    assert tuple((problem.code, problem.locale, problem.key) for problem in problems) == (
        ("unreadable_locale", "fr", ""),
    )
    assert messages._resolve("fr", "t") == "Hello"


def test_a_malformed_english_leaf_is_refused_when_the_catalogue_binds(build_catalog):
    """English that cannot render leaves every other locale nothing to fall back to.

    A good French translation used to rescue the key for French readers while an
    English reader still met the crash, and ``check()`` said nothing either way.
    Binding refuses it instead, so the author meets it in development rather than
    a user meeting it in production.
    """
    folder = build_catalog(
        {"en": {"a": {"hello": "Hi {name"}}, "fr": {"a": {"hello": "Salut {nom}"}}}
    )
    with pytest.raises(CatalogError, match=r"unsupported message template"):
        catalog(folder)


def test_a_structural_error_is_raised_at_bind_time_not_at_first_lookup(build_catalog):
    folder = build_catalog({"en": {"a": {"app": {"retries": 3}}}})
    with pytest.raises(CatalogError, match="every leaf must be a string"):
        catalog(folder)


def test_a_malformed_catalogue_raises_again_on_a_second_bind(build_catalog):
    """A failed __init__ must never populate the facade cache."""
    folder = build_catalog({"en": {"a": {"app": {"retries": 3}}}})
    with pytest.raises(CatalogError):
        catalog(folder)
    with pytest.raises(CatalogError):
        catalog(folder)


def test_a_plural_key_without_count_raises_a_format_error_in_strict_mode(build_catalog):
    messages = catalog(build_catalog(LAYOUT))
    with pytest.raises(MessageFormatError, match="needs a count"):
        messages._resolve("en", "chips.models")


def test_a_plural_key_without_count_raises_a_format_error_in_non_strict_mode(
    build_catalog,
):
    messages = catalog(build_catalog(LAYOUT), strict=False)
    with pytest.raises(MessageFormatError, match="needs a count"):
        messages._resolve("en", "chips.models")


def test_the_dedup_warning_names_the_locale_it_is_about(build_catalog, caplog):
    messages = catalog(build_catalog(LAYOUT), strict=False)
    with caplog.at_level(logging.WARNING, logger="sepalui.i18n"):
        messages._resolve("en", "app.nothing")
        messages._resolve("fr", "app.nothing")
    texts = [record.getMessage() for record in caplog.records]
    assert len(texts) == 2
    assert texts[0] != texts[1]
    assert "'en'" in texts[0]
    assert "'fr'" in texts[1]


def test_a_translation_whose_spec_needs_another_value_falls_back_to_english(
    build_catalog,
):
    """A name-only comparison passed this and then raised on a user's screen.

    ``{name:{width}}`` needs ``width`` as well, and ``{name!z}`` is a conversion
    ``str.format`` refuses. Both used to reach ``_resolve`` and raise
    ``MessageFormatError`` in French alone, which is the failure the overlay
    exists to prevent.
    """
    folder = build_catalog(
        {
            "en": {"a": {"hello": "Hello {name}", "bye": "Bye {name}"}},
            "fr": {"a": {"hello": "Bonjour {name:{width}}", "bye": "Salut {name!z}"}},
        }
    )
    messages = catalog(folder)

    assert messages._resolve("fr", "hello", name="Ana") == "Hello Ana"
    assert messages._resolve("fr", "bye", name="Ana") == "Bye Ana"

    reported = {(problem.code, problem.key) for problem in messages.check()}
    assert reported == {("malformed_template", "hello"), ("malformed_template", "bye")}
