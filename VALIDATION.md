# Validation - 26 December 2026

**Status: deployed and live in the Udacity AWS lab; the core rubric is verified.** The GitHub source integration and automatic push trigger were not verified because the lab rejected permissions for AWS CodeConnections. The actual successful AWS pipeline uses a private versioned S3 source rather than GitHub. The reviewer may need to accept this source-provider substitution. No guarantee of an official pass is made.

## Actual externally accessible API

The verified public ELB hostname and two numeric public IP addresses are provided in the submission notes.

The lab is temporary; the URL is confirmed only for the verification date and should be rechecked before submission. Use fictitious demo credentials.

## Rubric evidence

| # | Criterion | Verified result |
|---|---|---|
| 1 | Dockerfile compiles locally | Docker build successfully completed using Docker in AWS CloudShell; also rebuilt in CodeBuild. The workstation Docker socket was inaccessible from the local execution environment. |
| 2 | Correct Dockerfile commands | Python 3.12 base, pip requirements, non-root UID 10001, Gunicorn entrypoint, port 8080. Verified by real build and runtime. |
| 3 | Container image runs and endpoints respond | Five HTTP checks passed against the initial running Gunicorn container in CloudShell. The corrected numeric-UID image was subsequently rebuilt by CodeBuild and its running EKS endpoints also verified. |
| 4 | JWT_SECRET set in a file | .env_file supplied with an explicit non-secret demo placeholder. .env.example also included. |
| 5 | Buildspec uses Parameter Store JWT_SECRET | SecureString injected by CodeBuild, Kubernetes Secret confirmed with 64-byte JWT_SECRET value (value never printed). |
| 6 | CloudFormation default values | Original GitHub template has required cluster, repository, GitHub username, and role defaults. AWS template validation succeeded; lab S3 template created a separate working pipeline. GitHub connection itself not verified. |
| 7 | External IP submitted | Actual AWS ELB hostname and IP addresses supplied separately in reviewer notes; Kubernetes LoadBalancer service exposed port 80. |
| 8 | API successfully runs on EKS | Two Ready nodes; three Ready API replicas; all five public HTTP smoke checks passed. |
| 9 | Tests in AWS CodeBuild | 13 unit tests passed in the real CodeBuild execution; intentional test failed and aborted before deployment, original image unchanged. |

## Actual AWS environment and execution

- AWS region us-east-2; EKS cluster simple-jwt-api; two Ready worker nodes in api-workers.
- CloudFormation simple-jwt-api-pipeline: CREATE_COMPLETE.
- AWS CodePipeline simple-jwt-api-pipeline: successful first execution (with manual correction), then second clean autonomous successful execution.
- Initial Kubernetes error: named Docker image user could not be verified under runAsNonRoot. Corrected Dockerfile USER to 10001 and manifest runAsUser to 10001, retaining non-root and privilege restrictions. Validated manifest with Kubernetes dry-run, then reran pipeline.
- Clean baseline: 969ebb6e-3050-4816-ad42-0a22a3b73754, Succeeded.
- Intentional failure: e6c08ae1-dccf-4aca-8704-096e4ff8083c, Failed; pytest 1 failed, 13 passed and PRE_BUILD FAILED_WITH_ABORT. The prior versioned image remained unchanged. The original source archive was restored.
- Recovery execution: f1fe65a4-d201-49c7-9a21-189dcb774842, Succeeded. All three replicas Ready; five public HTTP checks passed after recovery. Final CodeBuild 85a3fb09-b9e4-46dc-98e8-498acef703ea SUCCEEDED.

## Evidence files

- evidence-local-pytest.txt and evidence-local-http-smoke-test.txt: previous workstation execution.
- evidence-aws-cloudshell-observed.txt: transcribed excerpts from observed live AWS CLI, Docker, Kubernetes and CodeBuild output.

## Submission note

The original GitHub-based template is included. The deployed lab pipeline uses private S3 (manual release on source update) because CodeConnections access was denied. This repository contains the submission code; GitHub was not connected to the live AWS pipeline, and no GitHub-triggered deployment is claimed. No AWS credentials, actual cloud JWT value, or JWT token are in this package. AWS lab may automatically expire; keep running for review if the lab permits it, then clean up project resources.
