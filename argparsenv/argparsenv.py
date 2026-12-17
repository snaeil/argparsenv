"""This module contains utilities for command line interfaces, icnluding argument parsing and configuration."""

from __future__ import annotations
import argparse
from typing import Any
from os import (
    path as os_path,
    getenv as os_getenv,
    getcwd as os_getcwd,
)
from dotenv import load_dotenv
from overrides import override

TRUE_VALUES = frozenset({"true", "1", "yes", "on"})
"""Environment values (compared case-insensitively) that turn a flag on."""
FALSE_VALUES = frozenset({"false", "0", "no", "off"})
"""Environment values (compared case-insensitively) that turn a flag off."""
FLAG_ACTIONS = (argparse.BooleanOptionalAction, "store_true", "store_false")
"""Actions whose environment values are converted to booleans."""


class ArgumentParser(argparse.ArgumentParser):
    """Enhances the standard argparse.ArgumentParser by adding the ability to read\
            default values from environment variables."""

    def __init__(self, *args, **kwargs):
        """Initializes the parser and loads the environment variables from the .env file.
        *args: inherited from argparse.ArgumentParser
        **kwargs: inherited from argparse.ArgumentParser

        Initializes the parser with the given arguments and loads the environment variables.
        >>> parser = ArgumentParser(description="This is a parser")
        """
        super().__init__(*args, **kwargs)
        load_dotenv(os_path.join(os_getcwd(), ".env"))

    def get_value_from_environment(
        self, env_key: None | str, fallback_value: None | str
    ) -> None | str:
        """Looks up the value of the given environment variable and returns it if it is\
                set or the fallback value otherwise. If the environment variable is set\
                both via the environment and the .env file, the value from\
                the environment is used.

        Args:
            env_key: The name of the environment variable to look up.
            fallback_value: The value to return if the environment variable is not set.

        Returns:
            A string containing the value of the environment variable or the fallback\
                    value if the environment variable is not set. May be None.
        """
        if env_key:
            env_key = env_key.strip()
            if env_key := env_key.strip():
                if (env_value := os_getenv(env_key.strip())) is not None:
                    return env_value
        return fallback_value

    @override
    def add_argument(self, *args, **kwargs):
        """Adds an argument to the parser and (in additon to the inherited method)\
                overrides the default value with the value of the environment variable\
                if it is set.

        Args:
            *args: Inherited from argparse.ArgumentParser.add_argument.
            **kwargs: Inherited from argparse.ArgumentParser.add_argument.\
                    Additionally, the keyword argument `env_var` is added.\
                    If `env_var` is set, the default value is tried to be read from\
                    the environment variable with the given name. A blank value\
                    counts as not set. Flags and arguments taking several values\
                    get their value converted like on the command line.\

        Returns:
            The original return value of argparse.ArgumentParser.add_argument.

        Example:
        >>> p = ArgumentParser().add_argument("--port", dest="port", env_var="MY_APP_DB_PORT", default="3306", )
        """

        if "env_var" in kwargs:
            env_var = kwargs.pop("env_var")
            env_value = self.get_value_from_environment(env_var, None)
            if env_value is not None and env_value.strip():
                kwargs["default"] = self._convert_env_value(env_var, env_value, kwargs)
        return super().add_argument(*args, **kwargs)

    def _convert_env_value(self, env_var: str, env_value: str, kwargs: dict) -> Any:
        """Converts an environment value the way the command line would.

        Args:
            env_var: The name of the environment variable.
            env_value: Its value, which is not blank.
            kwargs: The keyword arguments of the argument being added.

        Returns:
            For a flag, `True` or `False`. For an argument taking several values
            (`nargs` of `+`, `*` or a number), the whitespace-separated items, each
            converted with the argument's `type`. Otherwise the string itself, which
            argparse converts with `type` like any string default.
        """
        if kwargs.get("action") in FLAG_ACTIONS:
            value = env_value.strip().lower()
            if value in TRUE_VALUES:
                return True
            if value in FALSE_VALUES:
                return False
            self.error(
                f"environment variable {env_var}={env_value!r} is not a boolean, use "
                f"one of: {', '.join(sorted(TRUE_VALUES | FALSE_VALUES))}"
            )
        nargs = kwargs.get("nargs")
        if nargs in {"+", "*"} or isinstance(nargs, int):
            convert = kwargs.get("type") or str
            return [convert(item) for item in env_value.split()]
        return env_value
