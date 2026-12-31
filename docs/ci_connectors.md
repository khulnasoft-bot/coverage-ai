# CI connectors

CoverAgent includes connectors that normalize CI build information into a
single, provider-neutral data structure. The connectors do not make network
requests and do not expose credentials.

## Python usage

```python
from coveragent.ci_connectors import CIConnectorManager

context = CIConnectorManager().detect()
if context:
    print(context.provider)
    print(context.build_url)
    print(context.branch)
    print(context.commit_sha)
    print(context.pull_request)
```

Create a specific connector when provider detection is not needed:

```python
from coveragent.ci_connectors import GitHubActionsConnector

context = GitHubActionsConnector().get_context()
```

Supported providers are `GitHub Actions`, `Jenkins`, `CircleCI`, and
`Travis CI`. Custom providers can be added at runtime:

```python
from coveragent.ci_connectors import CIConnectorManager

CIConnectorManager.register("my_ci", MyConnector)
connector = CIConnectorManager.create("my_ci")
```

## GitHub Actions

No credentials are required for build metadata. The connector uses
`GITHUB_ACTIONS`, `GITHUB_RUN_ID`, `GITHUB_SERVER_URL`,
`GITHUB_REPOSITORY`, `GITHUB_HEAD_REF`, `GITHUB_REF_NAME`, `GITHUB_SHA`,
`GITHUB_JOB`, and `GITHUB_WORKSPACE`.

```yaml
- name: Run CoverAgent
  env:
    OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
  run: coveragent --coverage-type cobertura --source-file-path src/app.py --test-file-path tests/test_app.py --code-coverage-report-path coverage.xml --test-command "pytest --cov=src --cov-report=xml:coverage.xml" --desired-coverage 80 --max-iterations 3
```

## Jenkins

Enable the Jenkins Git integration and set the standard Jenkins environment
variables. The connector detects Jenkins from `JENKINS_URL`, `JENKINS_HOME`,
or `BUILD_URL` and reads `BUILD_ID`, `BUILD_URL`, `JOB_NAME`, `WORKSPACE`,
`GIT_BRANCH`, `BRANCH_NAME`, `CHANGE_BRANCH`, `CHANGE_ID`, and `GIT_COMMIT`.

```groovy
stage('Coverage') {
  environment {
    OPENAI_API_KEY = credentials('openai-api-key')
  }
  steps {
    sh 'coveragent --coverage-type cobertura --source-file-path src/app.py --test-file-path tests/test_app.py --code-coverage-report-path coverage.xml --test-command "pytest --cov=src --cov-report=xml:coverage.xml" --desired-coverage 80 --max-iterations 3'
  }
}
```

## CircleCI

The connector detects CircleCI through `CIRCLECI` and reads `CIRCLE_BUILD_NUM`,
`CIRCLE_BUILD_URL`, `CIRCLE_BRANCH`, `CIRCLE_SHA1`, `CIRCLE_PULL_REQUEST`,
`CIRCLE_JOB`, and `CIRCLE_WORKING_DIRECTORY`.

```yaml
jobs:
  coverage:
    docker:
      - image: cimg/python:3.12
    steps:
      - checkout
      - run:
          name: Run CoverAgent
          command: coveragent --coverage-type cobertura --source-file-path src/app.py --test-file-path tests/test_app.py --code-coverage-report-path coverage.xml --test-command "pytest --cov=src --cov-report=xml:coverage.xml" --desired-coverage 80 --max-iterations 3
```

Store `OPENAI_API_KEY` in CircleCI project environment variables or a context.

## Travis CI

The connector detects Travis CI through `TRAVIS` and reads `TRAVIS_BUILD_ID`,
`TRAVIS_BUILD_WEB_URL`, `TRAVIS_BRANCH`, `TRAVIS_PULL_REQUEST_BRANCH`,
`TRAVIS_COMMIT`, `TRAVIS_PULL_REQUEST`, `TRAVIS_JOB_NAME`, and
`TRAVIS_BUILD_DIR`.

```yaml
language: python
python:
  - "3.12"
script:
  - pytest --cov=src --cov-report=xml:coverage.xml
  - coveragent --coverage-type cobertura --source-file-path src/app.py --test-file-path tests/test_app.py --code-coverage-report-path coverage.xml --test-command "pytest --cov=src --cov-report=xml:coverage.xml" --desired-coverage 80 --max-iterations 3
```

Set `OPENAI_API_KEY` in Travis CI repository settings and mark it private.
