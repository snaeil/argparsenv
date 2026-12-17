"""Tests for the cli module."""

import argparse
from os import chdir, environ, getcwd, path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from argparsenv import ArgumentParser


class TestArgumentParser(TestCase):
    """Tests the ArgumentParser class."""

    def test_add_argument_expects_correct_default_from_fallback_with_env_var(self):
        """Tests that the default value of an argument is set correctly"""
        env_var_key = "MY_APP_PORT"
        cli_arg_key = "--port"
        cli_arg_dest = "port"
        default_arg_value = "3306"

        k = mock.patch.dict(environ, {})

        k.start()

        env_arg_parser = ArgumentParser()
        env_arg_parser.add_argument(
            cli_arg_key,
            dest=cli_arg_dest,
            env_var=env_var_key,
            default=default_arg_value,
        )

        k.stop()

        self.assertEqual(env_arg_parser.get_default("port"), default_arg_value)

    def test_add_argument_expects_correct_default_from_fallback_without_env_var(self):
        """Tests that the default value of an argument is set correctly"""
        cli_arg_key = "--port"
        cli_arg_dest = "port"
        default_arg_value = "3306"

        k = mock.patch.dict(environ, {})

        k.start()

        env_arg_parser = ArgumentParser()
        env_arg_parser.add_argument(
            cli_arg_key,
            dest=cli_arg_dest,
            default=default_arg_value,
        )

        k.stop()

        self.assertEqual(env_arg_parser.get_default("port"), default_arg_value)

    def test_add_argument_expects_correct_default_from_environment(self):
        """Tests that the default value of an argument is set from the environment"""
        env_var_key = "MY_APP_DB_PORT"
        env_var_value = "3307"
        cli_arg_key = "--port"
        cli_arg_dest = "port"
        default_arg_value = "3306"

        k = mock.patch.dict(environ, {env_var_key: env_var_value})

        k.start()

        env_arg_parser = ArgumentParser()
        env_arg_parser.add_argument(
            cli_arg_key,
            dest=cli_arg_dest,
            env_var=env_var_key,
            default=default_arg_value,
        )

        k.stop()

        self.assertEqual(env_arg_parser.get_default("port"), env_var_value)

    def test_add_argument_expects_correct_default_from_environment_with_spaces(self):
        """Tests that the default value of an argument is set from the environment"""
        env_var_key = "MY_APP_DB_PORT"
        env_var_value = "3307"
        cli_arg_key = "--port"
        cli_arg_dest = "port"
        default_arg_value = "3306"

        k = mock.patch.dict(environ, {env_var_key: env_var_value})

        k.start()

        env_arg_parser = ArgumentParser()
        env_arg_parser.add_argument(
            cli_arg_key,
            dest=cli_arg_dest,
            env_var=" " + env_var_key + " ",
            default=default_arg_value,
        )

        k.stop()

        self.assertEqual(env_arg_parser.get_default("port"), env_var_value)

    def test_get_value_from_environment(self):
        """Tests that the _get_value_from_environment method works as expected."""
        env_var_key = "MY_APP_DB_PORT"
        env_var_value = "3307"
        fallback_value = "foo"

        k = mock.patch.dict(environ, {env_var_key: env_var_value})

        k.start()

        env_arg_parser = ArgumentParser()

        self.assertEqual(
            env_arg_parser.get_value_from_environment(
                env_key=env_var_key, fallback_value=None
            ),
            env_var_value,
        )
        self.assertEqual(
            env_arg_parser.get_value_from_environment(
                env_key=" " + env_var_key + " ", fallback_value=None
            ),
            env_var_value,
        )
        self.assertEqual(
            env_arg_parser.get_value_from_environment(
                env_key=None, fallback_value=None
            ),
            None,
        )
        self.assertEqual(
            env_arg_parser.get_value_from_environment(
                env_key=None, fallback_value=fallback_value
            ),
            fallback_value,
        )
        self.assertEqual(
            env_arg_parser.get_value_from_environment(
                env_key="NOTHINGREAL", fallback_value=fallback_value
            ),
            fallback_value,
        )

        k.stop()


class TestEnvironmentValueConversion(TestCase):
    """Tests that environment values are converted like command line values."""

    def parse(self, env: dict, argv: list | None = None, **kwargs):
        """Adds `--value` reading `MY_APP_VALUE` and parses `argv` under `env`."""
        with mock.patch.dict(environ, env, clear=True):
            parser = ArgumentParser()
            parser.add_argument(
                "--value", dest="value", env_var="MY_APP_VALUE", **kwargs
            )
            return parser.parse_args(argv or []).value

    def test_list_is_split_on_whitespace(self):
        """A list argument gets the whitespace-separated items."""
        for nargs in ("+", "*"):
            with self.subTest(nargs=nargs):
                self.assertEqual(
                    self.parse({"MY_APP_VALUE": " a  a\tb "}, nargs=nargs, default=[]),
                    ["a", "a", "b"],
                )

    def test_list_items_get_type(self):
        """Each list item is converted with the argument's type."""
        self.assertEqual(
            self.parse({"MY_APP_VALUE": "1 2"}, nargs="+", type=int, default=[]),
            [1, 2],
        )

    def test_fixed_number_of_values_is_split(self):
        """An integer `nargs` also gets a list."""
        self.assertEqual(
            self.parse({"MY_APP_VALUE": "x y"}, nargs=2, default=None), ["x", "y"]
        )

    def test_single_value_gets_type(self):
        """A single value stays a string that argparse converts with `type`."""
        self.assertEqual(
            self.parse({"MY_APP_VALUE": "3307"}, type=int, default="3306"), 3307
        )

    def test_flag_values(self):
        """Flags accept the true and false spellings, case-insensitively."""
        cases = {
            "false": False,
            "0": False,
            "No": False,
            "OFF": False,
            "true": True,
            "1": True,
            "YES": True,
            " on ": True,
        }
        for action in (argparse.BooleanOptionalAction, "store_true", "store_false"):
            for raw, expected in cases.items():
                with self.subTest(action=action, raw=raw):
                    self.assertIs(
                        self.parse({"MY_APP_VALUE": raw}, action=action), expected
                    )

    def test_invalid_flag_value_exits(self):
        """A flag value that is not a boolean stops the program."""
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            self.parse({"MY_APP_VALUE": "maybe"}, action=argparse.BooleanOptionalAction)

    def test_blank_value_keeps_default(self):
        """A blank value counts as not set."""
        for raw in ("", "  "):
            with self.subTest(raw=raw):
                self.assertEqual(
                    self.parse({"MY_APP_VALUE": raw}, nargs="+", default=["d"]), ["d"]
                )
                self.assertIs(
                    self.parse(
                        {"MY_APP_VALUE": raw},
                        action=argparse.BooleanOptionalAction,
                        default=True,
                    ),
                    True,
                )
                self.assertEqual(
                    self.parse({"MY_APP_VALUE": raw}, default="3306"), "3306"
                )

    def test_command_line_overrides_environment(self):
        """A command line value wins over the environment."""
        self.assertEqual(
            self.parse({"MY_APP_VALUE": "a b"}, ["--value", "c"], nargs="+"), ["c"]
        )
        self.assertIs(
            self.parse(
                {"MY_APP_VALUE": "true"},
                ["--no-value"],
                action=argparse.BooleanOptionalAction,
            ),
            False,
        )

    def test_dotenv_values_are_converted(self):
        """Values loaded from `.env` are converted as well."""
        cwd = getcwd()
        with TemporaryDirectory() as directory:
            with open(path.join(directory, ".env"), "w", encoding="utf-8") as f:
                f.write('MY_APP_LIST="x y"\nMY_APP_FLAG=false\n')
            chdir(directory)
            try:
                with mock.patch.dict(environ, {}, clear=True):
                    parser = ArgumentParser()
                    parser.add_argument("--list", env_var="MY_APP_LIST", nargs="+")
                    parser.add_argument(
                        "--flag",
                        env_var="MY_APP_FLAG",
                        action=argparse.BooleanOptionalAction,
                        default=True,
                    )
                    args = parser.parse_args([])
            finally:
                chdir(cwd)
        self.assertEqual((args.list, args.flag), (["x", "y"], False))
