import sys
import os
import json

from os.path import abspath, dirname, exists, join
from typing import Mapping

from dynaconf import Dynaconf

try:
    import tomllib
except ImportError:  # pragma: no cover - Python < 3.11
    import tomli as tomllib

SETTINGS_FILES = [
    "behavior_analysis_prompt.toml",
    "test_generation_prompt.toml",
    "language_extensions.toml",
    "analyze_suite_test_headers_indentation.toml",
    "analyze_suite_test_insert_line.toml",
    "analyze_test_run_failure.toml",
    "analyze_test_against_context.toml",
    "adapt_test_command_for_a_single_test_via_ai.toml",
    "configuration.toml",
]

USER_SETTINGS_FILES = (
    ".coveragent.toml",
    "coveragent.toml",
    "coverage-ai.toml",
)

SETTINGS_FILE_ENV_VAR = "COVERAGENT_SETTINGS_FILE"

ALLOWED_SETTINGS = {
    "model",
    "model_full_repo",
    "desired_coverage",
    "desired_coverage_full_repo",
    "max_iterations",
    "max_test_files_allowed_to_analyze",
    "api_base",
    "max_run_time_sec",
    "max_tests_per_run",
    "allowed_initial_test_analysis_attempts",
    "model_retries",
    "run_tests_multiple_times",
    "branch",
    "project_language",
    "coverage_type",
    "log_file_path",
    "log_db_path",
    "report_filepath",
    "responses_folder",
    "coveragent_host_folder",
    "coveragent_container_folder",
    "docker_hash_display_length",
    "record_replay_hash_display_length",
    "fuzzy_lookup_threshold",
    "fuzzy_lookup_prefix_length",
    "fuzzy_lookup_best_ratio",
    "source_file_path",
    "test_file_path",
    "project_root",
    "test_file_output_path",
    "code_coverage_report_path",
    "test_command",
    "test_command_dir",
    "included_files",
    "additional_instructions",
    "strict_coverage",
    "look_for_oldest_unchanged_test_file",
    "run_each_test_separately",
    "record_mode",
    "suppress_log_files",
    "use_report_coverage_feature_flag",
    "diff_coverage",
    "data_sources",
}

INTEGER_SETTINGS = {
    "desired_coverage",
    "desired_coverage_full_repo",
    "max_iterations",
    "max_test_files_allowed_to_analyze",
    "max_run_time_sec",
    "max_tests_per_run",
    "allowed_initial_test_analysis_attempts",
    "model_retries",
    "run_tests_multiple_times",
    "docker_hash_display_length",
    "record_replay_hash_display_length",
    "fuzzy_lookup_threshold",
    "fuzzy_lookup_prefix_length",
    "fuzzy_lookup_best_ratio",
}

BOOLEAN_SETTINGS = {
    "strict_coverage",
    "look_for_oldest_unchanged_test_file",
    "run_each_test_separately",
    "record_mode",
    "suppress_log_files",
    "use_report_coverage_feature_flag",
    "diff_coverage",
}

STRING_SETTINGS = ALLOWED_SETTINGS - INTEGER_SETTINGS - BOOLEAN_SETTINGS


class SettingsValidationError(ValueError):
    """Raised when a user settings file contains invalid configuration."""


def find_user_settings_file(start_dir: str | None = None) -> str | None:
    """Locate an explicit or project-local settings file."""
    configured_path = os.getenv(SETTINGS_FILE_ENV_VAR)
    if configured_path:
        return abspath(os.path.expanduser(configured_path))

    for directory in (start_dir, os.getcwd()):
        if not directory:
            continue
        for name in USER_SETTINGS_FILES:
            candidate = join(abspath(directory), name)
            if exists(candidate):
                return candidate
    return None


def load_settings_data(path: str) -> dict:
    """Load and validate a TOML settings file."""
    with open(path, "rb") as settings_file:
        data = tomllib.load(settings_file)

    default = data.get("default")
    if not isinstance(default, Mapping):
        raise SettingsValidationError(
            f"{path}: settings must define a [default] table"
        )

    unknown = set(default) - ALLOWED_SETTINGS
    if unknown:
        names = ", ".join(sorted(unknown))
        raise SettingsValidationError(
            f"{path}: unknown setting(s) in [default]: {names}"
        )

    for name, value in default.items():
        if name == "data_sources":
            continue
        if name in INTEGER_SETTINGS:
            if isinstance(value, bool) or not isinstance(value, int):
                raise SettingsValidationError(
                    f"{path}: {name} must be an integer"
                )
        elif name in BOOLEAN_SETTINGS and not isinstance(value, bool):
            raise SettingsValidationError(f"{path}: {name} must be a boolean")
        elif name in STRING_SETTINGS and not isinstance(value, (str, list)):
            raise SettingsValidationError(f"{path}: {name} must be a string")

    if "coverage_type" in default and default["coverage_type"] not in {
        "lcov",
        "cobertura",
        "jacoco",
    }:
        raise SettingsValidationError(
            f"{path}: coverage_type must be one of lcov, cobertura, or jacoco"
        )

    for name in ("desired_coverage", "desired_coverage_full_repo"):
        if name in default and not 0 <= default[name] <= 100:
            raise SettingsValidationError(
                f"{path}: {name} must be between 0 and 100"
            )

    if "data_sources" in default:
        data_sources = default["data_sources"]
        if not isinstance(data_sources, (list, dict)):
            raise SettingsValidationError(
                f"{path}: data_sources must be a table or list of tables"
            )
        if isinstance(data_sources, dict):
            data_sources = list(data_sources.values())
        for source in data_sources:
            if not isinstance(source, dict):
                raise SettingsValidationError(
                    f"{path}: each data_sources entry must be a table"
                )
            if not source.get("type"):
                raise SettingsValidationError(
                    f"{path}: each data_sources entry requires type"
                )
            source_type = str(source["type"]).lower()
            if source_type not in {"api", "http", "http_api"}:
                raise SettingsValidationError(
                    f"{path}: unsupported data source type '{source_type}'"
                )
            if not (source.get("url") or source.get("endpoint")):
                raise SettingsValidationError(
                    f"{path}: {source_type} data source requires url"
                )

    return dict(default)


def _parse_environment_value(name: str, value: str):
    if name == "data_sources":
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise SettingsValidationError(
                "Environment setting for data_sources must be valid JSON"
            ) from exc
        if not isinstance(parsed, (list, dict)):
            raise SettingsValidationError(
                "Environment setting for data_sources must be a table or JSON array"
            )
        return parsed
    if name in BOOLEAN_SETTINGS:
        normalized = value.strip().lower()
        if normalized not in {"true", "false", "1", "0", "yes", "no", "on", "off"}:
            raise SettingsValidationError(
                f"Environment setting for {name} must be a boolean"
            )
        return normalized in {"true", "1", "yes", "on"}
    if name in INTEGER_SETTINGS:
        try:
            return int(value)
        except ValueError as exc:
            raise SettingsValidationError(
                f"Environment setting for {name} must be an integer"
            ) from exc
    if name == "included_files":
        return value.split(os.pathsep) if value else []
    return value


def get_environment_overrides() -> dict:
    """Return COVERAGENT_* environment overrides and LOG_DB_PATH."""
    overrides = {}
    for name in ALLOWED_SETTINGS:
        env_name = f"COVERAGENT_{name.upper()}"
        value = os.getenv(env_name)
        if value is not None:
            overrides[name] = _parse_environment_value(name, value)

    log_db_path = os.getenv("LOG_DB_PATH")
    if log_db_path:
        overrides["log_db_path"] = log_db_path
    return overrides


def extract_settings_file_arg(argv: list[str] | None = None) -> str | None:
    """Extract --settings-file from argv before full argument parsing."""
    argv = sys.argv[1:] if argv is None else argv
    for index, argument in enumerate(argv):
        if argument.startswith("--settings-file="):
            return argument.split("=", 1)[1]
        if argument == "--settings-file" and index + 1 < len(argv):
            return argv[index + 1]
    return None


class SingletonSettings:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(SingletonSettings, cls).__new__(cls)
        return cls._instance

    def __init__(self, settings_file: str | None = None):
        """
        Initialize the SingletonSettings instance by loading settings from the specified configuration files.
        Check if the 'settings' attribute is not already set, then construct the paths to the settings files based on the current directory.
        Ensure that all settings files exist by checking their presence using the 'os.path.exists' function.
        If any of the settings files are missing, raise a 'FileNotFoundError' with a message indicating the missing file.
        Finally, initialize the 'settings' attribute with a Dynaconf instance using the specified settings files and configuration options.

        Parameters:
            self: SingletonSettings
                The SingletonSettings instance to be initialized.

        Raises:
            FileNotFoundError: If any of the specified settings files are not found.

        Returns:
            None
        """
        resolved_file = None
        if settings_file:
            resolved_file = abspath(os.path.expanduser(settings_file))
        else:
            resolved_file = find_user_settings_file()

        if not hasattr(self, "settings") or getattr(self, "resolved_file", None) != resolved_file:
            # Determine the base directory for bundled app or normal environment
            base_dir = getattr(sys, "_MEIPASS", dirname(abspath(__file__)))

            settings_files = [join(base_dir, f) for f in SETTINGS_FILES]

            # Ensure all settings files exist
            for file_path in settings_files:
                if not exists(file_path):
                    raise FileNotFoundError(f"Settings file not found: {file_path}")

            if resolved_file:
                if not exists(resolved_file):
                    raise SettingsValidationError(
                        f"Settings file not found: {resolved_file}"
                    )
                load_settings_data(resolved_file)
                settings_files.append(resolved_file)

            self.settings = Dynaconf(
                envvar_prefix=False, merge_enabled=True, settings_files=settings_files
            )
            self.resolved_file = resolved_file

            environment_overrides = get_environment_overrides()
            if environment_overrides:
                default = self.settings.get("default")
                for name, value in environment_overrides.items():
                    default[name] = value


def get_settings(settings_file: str | None = None) -> Dynaconf:
    return SingletonSettings(settings_file).settings
