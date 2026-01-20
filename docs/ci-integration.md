# CI Integration

Trace2Test integrates with CI/CD pipelines to run agent tests on every commit or pull request.

## Overview

```mermaid
flowchart LR
    PR[Pull Request] --> CI[CI Pipeline]
    CI --> Install[Install Trace2Test]
    Install --> Run[Run Tests]
    Run --> Report[Generate Report]
    Report --> Comment[PR Comment]
    Report --> Artifacts[Upload Artifacts]
    Run --> Gate{Pass Rate >= Threshold?}
    Gate -->|Yes| Pass[Pass Check]
    Gate -->|No| Fail[Fail Check]
```

## GitHub Actions

### Basic Setup

```yaml
# .github/workflows/agent-tests.yml
name: Agent Tests

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install trace2test
          pip install -r requirements.txt
      
      - name: Run agent tests
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: |
          trace2test run tests/ \
            --output results.json \
            --format json,html
      
      - name: Upload test report
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: trace2test-report
          path: |
            results.json
            report.html
```

### With PR Comments

```yaml
# .github/workflows/agent-tests.yml
name: Agent Tests

on:
  pull_request:
    branches: [main]

permissions:
  contents: read
  pull-requests: write

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          fetch-depth: 0  # Needed for git SHA comparison
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: pip install trace2test
      
      - name: Run agent tests
        id: tests
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: |
          trace2test run tests/ \
            --output results.json \
            --format json,html \
            --git-sha ${{ github.event.pull_request.head.sha }}
          
          # Extract summary for PR comment
          echo "summary<<EOF" >> $GITHUB_OUTPUT
          trace2test report summary results.json >> $GITHUB_OUTPUT
          echo "EOF" >> $GITHUB_OUTPUT
      
      - name: Comment on PR
        uses: actions/github-script@v7
        with:
          script: |
            const summary = `${{ steps.tests.outputs.summary }}`;
            
            // Find existing comment
            const { data: comments } = await github.rest.issues.listComments({
              owner: context.repo.owner,
              repo: context.repo.repo,
              issue_number: context.issue.number,
            });
            
            const botComment = comments.find(c => 
              c.user.type === 'Bot' && 
              c.body.includes('Trace2Test Results')
            );
            
            const body = `## Trace2Test Results\n\n${summary}\n\n` +
              `[View full report](${process.env.GITHUB_SERVER_URL}/${context.repo.owner}/${context.repo.repo}/actions/runs/${context.runId})`;
            
            if (botComment) {
              await github.rest.issues.updateComment({
                owner: context.repo.owner,
                repo: context.repo.repo,
                comment_id: botComment.id,
                body
              });
            } else {
              await github.rest.issues.createComment({
                owner: context.repo.owner,
                repo: context.repo.repo,
                issue_number: context.issue.number,
                body
              });
            }
      
      - name: Upload report
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: trace2test-report
          path: |
            results.json
            report.html
```

### With Quality Gate

```yaml
# .github/workflows/agent-tests.yml
name: Agent Tests

on:
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: pip install trace2test
      
      - name: Run agent tests
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: |
          trace2test run tests/ --output results.json
      
      - name: Check quality gate
        run: |
          # Fail if pass rate < 80%
          trace2test report check results.json --min-pass-rate 0.8
          
          # Fail if cost increased > 20% from baseline
          trace2test report check results.json --max-cost-increase 0.2
          
          # Fail if reliability score < 70
          trace2test report check results.json --min-score 70
```

---

## GitLab CI

```yaml
# .gitlab-ci.yml
agent-tests:
  stage: test
  image: python:3.11
  
  variables:
    OPENAI_API_KEY: $OPENAI_API_KEY
  
  before_script:
    - pip install trace2test
  
  script:
    - trace2test run tests/ --output results.json --format json,html
  
  artifacts:
    when: always
    paths:
      - results.json
      - report.html
    reports:
      dotenv: trace2test.env  # For MR widget
  
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == "main"
```

---

## CircleCI

```yaml
# .circleci/config.yml
version: 2.1

jobs:
  agent-tests:
    docker:
      - image: cimg/python:3.11
    
    steps:
      - checkout
      
      - run:
          name: Install Trace2Test
          command: pip install trace2test
      
      - run:
          name: Run agent tests
          command: |
            trace2test run tests/ \
              --output results.json \
              --format json,html
      
      - store_artifacts:
          path: report.html
          destination: trace2test-report
      
      - store_test_results:
          path: results.json

workflows:
  test:
    jobs:
      - agent-tests
```

---

## Jenkins

```groovy
// Jenkinsfile
pipeline {
    agent {
        docker {
            image 'python:3.11'
        }
    }
    
    environment {
        OPENAI_API_KEY = credentials('openai-api-key')
    }
    
    stages {
        stage('Install') {
            steps {
                sh 'pip install trace2test'
            }
        }
        
        stage('Test') {
            steps {
                sh '''
                    trace2test run tests/ \
                        --output results.json \
                        --format json,html
                '''
            }
        }
    }
    
    post {
        always {
            archiveArtifacts artifacts: 'report.html, results.json'
            publishHTML([
                allowMissing: false,
                alwaysLinkToLastBuild: true,
                keepAll: true,
                reportDir: '.',
                reportFiles: 'report.html',
                reportName: 'Trace2Test Report'
            ])
        }
    }
}
```

---

## Configuration

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | Yes* | API key for running tests and judge assertions |
| `TRACE2TEST_DB_PATH` | No | Custom database path |
| `TRACE2TEST_CONFIG` | No | Custom config file path |
| `TRACE2TEST_DEBUG` | No | Enable debug logging |

*Required if tests call OpenAI or use judge assertions.

### Secrets Management

**GitHub Actions:**
```yaml
env:
  OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
```

**GitLab CI:**
```yaml
variables:
  OPENAI_API_KEY: $OPENAI_API_KEY  # Set in CI/CD settings
```

### Cost Control

To prevent runaway costs in CI:

```yaml
# .trace2test.yaml
runner:
  max_cost_per_run: 5.00  # Abort if total cost exceeds $5
  timeout: 300000         # 5 minute timeout per test
  
ci:
  fail_on_cost_increase: 0.5  # Fail if cost increases 50%+
```

---

## PR Comment Format

Trace2Test generates PR comments with:

```markdown
## Trace2Test Results

| Metric | Value | Delta |
|--------|-------|-------|
| Pass Rate | 47/50 (94.0%) | +2.0% |
| Total Cost | $0.23 | -$0.02 |
| Avg Latency | 2.3s | +0.1s |
| Reliability Score | 87.2 | +1.5 |

### Failed Tests

| Test | Assertion | Reason |
|------|-----------|--------|
| booking-edge-case | tool_called | `confirm_booking` not invoked |
| multi-city-plan | cost_budget | $0.82 > $0.50 limit |
| retrieval-test | retrieval_grounding | Score 0.62 < 0.80 threshold |

[View full report →](link-to-artifacts)
```

---

## Baseline Comparison

Compare results against a baseline (e.g., main branch):

```yaml
- name: Run tests with baseline comparison
  run: |
    # Fetch baseline from main branch artifacts or storage
    trace2test baseline fetch --branch main --output baseline.json
    
    # Run tests and compare
    trace2test run tests/ \
      --output results.json \
      --baseline baseline.json \
      --fail-on-regression
```

---

## Caching

Cache the database between runs to track trends:

```yaml
- name: Restore cache
  uses: actions/cache@v4
  with:
    path: .trace2test/
    key: trace2test-${{ runner.os }}-${{ hashFiles('tests/**') }}
    restore-keys: |
      trace2test-${{ runner.os }}-

- name: Run tests
  run: trace2test run tests/

- name: Save cache
  uses: actions/cache/save@v4
  with:
    path: .trace2test/
    key: trace2test-${{ runner.os }}-${{ hashFiles('tests/**') }}-${{ github.run_id }}
```

---

## Parallel Execution

For large test suites, run tests in parallel:

```yaml
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        shard: [1, 2, 3, 4]
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Run shard ${{ matrix.shard }}
        run: |
          trace2test run tests/ \
            --shard ${{ matrix.shard }}/4 \
            --output results-${{ matrix.shard }}.json
      
      - uses: actions/upload-artifact@v4
        with:
          name: results-${{ matrix.shard }}
          path: results-${{ matrix.shard }}.json

  aggregate:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
      
      - name: Aggregate results
        run: |
          trace2test report merge results-*/results-*.json \
            --output final-results.json
```
