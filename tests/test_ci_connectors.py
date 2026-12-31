import pytest

from coveragent.ci_connectors import (
    CircleCIConnector,
    CIConnectorManager,
    GitHubActionsConnector,
    JenkinsConnector,
    TravisCIConnector,
)


def test_github_actions_connector_normalizes_context():
    connector = GitHubActionsConnector(
        {
            "GITHUB_ACTIONS": "true",
            "GITHUB_RUN_ID": "123",
            "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_REPOSITORY": "envrs/coverage-ai",
            "GITHUB_HEAD_REF": "feature/ci",
            "GITHUB_SHA": "abc123",
            "GITHUB_JOB": "test",
            "GITHUB_WORKSPACE": "/github/workspace",
            "GITHUB_REF_NAME": "123/merge",
        }
    )

    context = connector.get_context()

    assert context.provider == "github_actions"
    assert context.build_id == "123"
    assert context.build_url.endswith("/envrs/coverage-ai/actions/runs/123")
    assert context.branch == "feature/ci"
    assert context.commit_sha == "abc123"
    assert context.job_name == "test"
    assert context.pull_request == "123"


def test_jenkins_connector_normalizes_context():
    context = JenkinsConnector(
        {
            "JENKINS_URL": "https://jenkins.example/",
            "BUILD_URL": "https://jenkins.example/job/test/42/",
            "BUILD_ID": "42",
            "CHANGE_ID": "17",
            "CHANGE_BRANCH": "feature/jenkins",
            "GIT_COMMIT": "def456",
            "JOB_NAME": "coverage-ai/test",
            "WORKSPACE": "/workspace",
        }
    ).get_context()

    assert context.provider == "jenkins"
    assert context.build_id == "42"
    assert context.pull_request == "17"
    assert context.branch == "feature/jenkins"


def test_circleci_connector_normalizes_context():
    context = CircleCIConnector(
        {
            "CIRCLECI": "true",
            "CIRCLE_BUILD_NUM": "99",
            "CIRCLE_BUILD_URL": "https://circleci.example/99",
            "CIRCLE_BRANCH": "main",
            "CIRCLE_SHA1": "sha-circle",
            "CIRCLE_PULL_REQUEST": "https://github.com/envrs/coverage-ai/pull/8",
            "CIRCLE_JOB": "test",
            "CIRCLE_WORKING_DIRECTORY": "/tmp/project",
        }
    ).get_context()

    assert context.provider == "circleci"
    assert context.pull_request == "8"
    assert context.workspace == "/tmp/project"


def test_travis_connector_normalizes_context():
    context = TravisCIConnector(
        {
            "TRAVIS": "true",
            "TRAVIS_BUILD_ID": "700",
            "TRAVIS_BUILD_WEB_URL": "https://app.travis-ci.com/envrs/coverage-ai/builds/700",
            "TRAVIS_PULL_REQUEST_BRANCH": "feature/travis",
            "TRAVIS_COMMIT": "sha-travis",
            "TRAVIS_PULL_REQUEST": "21",
            "TRAVIS_JOB_NAME": "Python 3.12",
            "TRAVIS_BUILD_DIR": "/travis/build",
        }
    ).get_context()

    assert context.provider == "travis_ci"
    assert context.pull_request == "21"
    assert context.branch == "feature/travis"


def test_manager_auto_detects_only_active_connector():
    manager = CIConnectorManager(
        {
            "CIRCLECI": "true",
            "CIRCLE_BUILD_NUM": "5",
        }
    )
    context = manager.detect()

    assert context is not None
    assert context.provider == "circleci"
    assert context.build_id == "5"
    assert manager.detected_provider == "circleci"


def test_manager_returns_none_outside_ci():
    assert CIConnectorManager({}).detect() is None


def test_manager_rejects_unknown_provider():
    with pytest.raises(ValueError, match="Unknown CI provider"):
        CIConnectorManager.create("unknown")
