"""CI provider connectors for normalized build and pull-request context."""

import os
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from typing import Iterable, Mapping, Optional


@dataclass(frozen=True)
class CIContext:
    """Normalized information about the CI build that is running."""

    provider: str
    build_id: str = ""
    build_url: str = ""
    branch: str = ""
    commit_sha: str = ""
    pull_request: str = ""
    job_name: str = ""
    workspace: str = ""
    is_ci: bool = True

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def build_number(self) -> str:
        return self.build_id


class CIConnector(ABC):
    """Reusable interface for CI provider integrations."""

    name = "ci"

    def __init__(self, environ: Optional[Mapping[str, str]] = None):
        self.environ = environ if environ is not None else os.environ

    @abstractmethod
    def detect(self) -> bool:
        """Return whether this connector is running in its CI platform."""

    @abstractmethod
    def get_context(self) -> CIContext:
        """Collect normalized build metadata for the current job."""

    @property
    def is_ci(self) -> bool:
        return self.detect()

    def get_build_info(self) -> CIContext:
        """Compatibility alias for get_context."""
        return self.get_context()

    def collect(self) -> CIContext:
        """Compatibility alias for get_context."""
        return self.get_context()


class GitHubActionsConnector(CIConnector):
    name = "github_actions"

    def detect(self) -> bool:
        return str(self.environ.get("GITHUB_ACTIONS", "")).lower() == "true"

    def get_context(self) -> CIContext:
        run_id = str(self.environ.get("GITHUB_RUN_ID", ""))
        server_url = str(self.environ.get("GITHUB_SERVER_URL", "")).rstrip("/")
        repository = str(self.environ.get("GITHUB_REPOSITORY", "")).strip("/")
        build_url = str(self.environ.get("GITHUB_RUN_URL", ""))
        if not build_url and run_id and server_url and repository:
            build_url = f"{server_url}/{repository}/actions/runs/{run_id}"

        pull_request = str(self.environ.get("GITHUB_PR_NUMBER", "")).strip()
        if not pull_request:
            ref_name = str(self.environ.get("GITHUB_REF_NAME", ""))
            if ref_name.endswith("/merge") and ref_name.count("/") == 1:
                pull_request = ref_name.split("/", 1)[0]
            elif ref_name.startswith("pull/") and ref_name.endswith("/merge"):
                pull_request = ref_name.split("/")[1]
            else:
                github_ref = str(self.environ.get("GITHUB_REF", ""))
                if github_ref.startswith("refs/pull/") and github_ref.endswith("/merge"):
                    pull_request = github_ref.split("/")[2]

        return CIContext(
            provider=self.name,
            build_id=run_id,
            build_url=build_url,
            branch=str(
                self.environ.get("GITHUB_HEAD_REF")
                or self.environ.get("GITHUB_REF_NAME")
                or ""
            ),
            commit_sha=str(self.environ.get("GITHUB_SHA", "")),
            pull_request=pull_request,
            job_name=str(self.environ.get("GITHUB_JOB", "")),
            workspace=str(self.environ.get("GITHUB_WORKSPACE", "")),
            is_ci=self.detect(),
        )


class JenkinsConnector(CIConnector):
    name = "jenkins"

    def detect(self) -> bool:
        return bool(
            self.environ.get("JENKINS_URL")
            or self.environ.get("JENKINS_HOME")
            or self.environ.get("BUILD_URL")
        )

    def get_context(self) -> CIContext:
        return CIContext(
            provider=self.name,
            build_id=str(self.environ.get("BUILD_ID") or self.environ.get("BUILD_NUMBER") or ""),
            build_url=str(self.environ.get("BUILD_URL", "")),
            branch=str(
                self.environ.get("CHANGE_BRANCH")
                or self.environ.get("GIT_BRANCH")
                or self.environ.get("BRANCH_NAME")
                or ""
            ),
            commit_sha=str(self.environ.get("GIT_COMMIT", "")),
            pull_request=str(self.environ.get("CHANGE_ID", "")),
            job_name=str(self.environ.get("JOB_NAME", "")),
            workspace=str(self.environ.get("WORKSPACE", "")),
            is_ci=self.detect(),
        )


class CircleCIConnector(CIConnector):
    name = "circleci"

    def detect(self) -> bool:
        return str(self.environ.get("CIRCLECI", "")).lower() == "true"

    def get_context(self) -> CIContext:
        return CIContext(
            provider=self.name,
            build_id=str(self.environ.get("CIRCLE_BUILD_NUM", "")),
            build_url=str(self.environ.get("CIRCLE_BUILD_URL", "")),
            branch=str(self.environ.get("CIRCLE_BRANCH", "")),
            commit_sha=str(self.environ.get("CIRCLE_SHA1", "")),
            pull_request=str(self.environ.get("CIRCLE_PULL_REQUEST", "")).rstrip("/").rsplit("/", 1)[-1],
            job_name=str(self.environ.get("CIRCLE_JOB", "")),
            workspace=str(self.environ.get("CIRCLE_WORKING_DIRECTORY") or self.environ.get("CIRCLE_WORKSPACE") or ""),
            is_ci=self.detect(),
        )


class TravisCIConnector(CIConnector):
    name = "travis_ci"

    def detect(self) -> bool:
        return str(self.environ.get("TRAVIS", "")).lower() == "true"

    def get_context(self) -> CIContext:
        pull_request = str(self.environ.get("TRAVIS_PULL_REQUEST", "")).strip()
        if pull_request == "false":
            pull_request = ""

        return CIContext(
            provider=self.name,
            build_id=str(self.environ.get("TRAVIS_BUILD_ID", "")),
            build_url=str(self.environ.get("TRAVIS_BUILD_WEB_URL", "")),
            branch=str(
                self.environ.get("TRAVIS_PULL_REQUEST_BRANCH")
                or self.environ.get("TRAVIS_BRANCH")
                or ""
            ),
            commit_sha=str(self.environ.get("TRAVIS_COMMIT", "")),
            pull_request=pull_request,
            job_name=str(self.environ.get("TRAVIS_JOB_NAME", "")),
            workspace=str(self.environ.get("TRAVIS_BUILD_DIR", "")),
            is_ci=self.detect(),
        )


# Short spelling aliases make the API natural for callers.
GithubActionsConnector = GitHubActionsConnector
TravisConnector = TravisCIConnector
GitHubActions = GitHubActionsConnector
Jenkins = JenkinsConnector
CircleCI = CircleCIConnector
TravisCI = TravisCIConnector


class CIConnectorManager:
    """Create, detect, and run configured CI connectors."""

    _types = {
        "github_actions": GitHubActionsConnector,
        "github": GitHubActionsConnector,
        "jenkins": JenkinsConnector,
        "circleci": CircleCIConnector,
        "circle": CircleCIConnector,
        "travis_ci": TravisCIConnector,
        "travis": TravisCIConnector,
    }

    def __init__(
        self,
        environ: Optional[Mapping[str, str]] = None,
        connectors: Optional[Iterable[CIConnector]] = None,
    ):
        self.environ = environ if environ is not None else os.environ
        self.connectors = (
            list(connectors)
            if connectors is not None
            else [
                GitHubActionsConnector(self.environ),
                JenkinsConnector(self.environ),
                CircleCIConnector(self.environ),
                TravisCIConnector(self.environ),
            ]
        )

    @classmethod
    def register_type(cls, name: str, implementation):
        cls._types[str(name).lower()] = implementation

    @classmethod
    def register(cls, name: str, implementation):
        cls.register_type(name, implementation)

    @classmethod
    def create(cls, provider: str, environ: Optional[Mapping[str, str]] = None) -> CIConnector:
        implementation = cls._types.get(str(provider).lower())
        if implementation is None:
            raise ValueError(
                f"Unknown CI provider '{provider}'. "
                "Available providers: " + ", ".join(sorted(cls._types))
            )
        return implementation(environ)

    def detect(self) -> Optional[CIContext]:
        for connector in self.connectors:
            if connector.detect():
                return connector.get_context()
        return None

    def auto_detect(self) -> Optional[CIContext]:
        return self.detect()

    def get_context(self) -> Optional[CIContext]:
        return self.detect()

    @property
    def detected_provider(self) -> Optional[str]:
        context = self.detect()
        return context.provider if context else None


CIManager = CIConnectorManager
