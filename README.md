# Deploy Your Flask App to Kubernetes Using EKS

Udacity Server Deployment and Containerization project, adapted from the official [starter repository](https://github.com/udacity/cd0157-Server-Deployment-and-Containerization).

## Architecture

GitHub commit -> AWS CodePipeline source -> AWS CodeBuild (pytest -> build image -> push to ECR -> update EKS) -> Kubernetes Deployment (3 replicas) and LoadBalancer service -> HTTP client.

The project API issues demonstration JWTs for supplied email/password fields. It is not a real user authentication system; never send real passwords to the demonstration service. JWTs are signed, not encrypted.

## 1. Run locally

Use Python 3.12/3.13. The tracked `.env_file` is an explicitly non-secret demo placeholder for the rubric. Copy `.env.example` locally or supply your own secret in an untracked local file; never commit real secret values or AWS credentials.

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item .env.example .env.local
$env:JWT_SECRET='local-development-secret-not-for-production'
$env:LOG_LEVEL='INFO'
.\.venv\Scripts\python -m pytest -q test_main.py
.\.venv\Scripts\python main.py
```

In another terminal: `python smoke_test.py http://localhost:8080`.

## 2. Containerize

Start Docker Desktop and ensure the Linux Docker engine is available.

```powershell
docker build -t simple-jwt-api:local .
docker run --rm --name simple-jwt-api-local --env-file .env.local -p 80:8080 simple-jwt-api:local
```

In another terminal: `python smoke_test.py http://localhost:80`. Save actual console output as evidence. If port 80 is in use, map a different host port and use that port for smoke tests.

## 3. GitHub and AWS prerequisites

- Create/fork the repository under the GitHub username configured in the CloudFormation template. Use the actual branch (the default is main).
- Commit the project files, excluding `.env`, actual configured secret files, local dependencies, and credentials; only the demonstration `.env_file` placeholder is tracked. Never upload the parent directory's AWS credential file.
- Install AWS CLI v2, eksctl and kubectl. Use valid AWS credentials with permissions to create EKS, CloudFormation, IAM, EC2, ECR, CodePipeline, CodeBuild, S3 and SSM resources.
- AWS resources may incur charges; keep the resources for the required project review period and then remove them.
- Use us-east-2 throughout. Check that EKS supports the cluster version and keep the kubectl minor version within one of the cluster version. Adjust both files if needed.
- In the AWS CodePipeline console, create a GitHub (GitHub App) CodeConnections connection in us-east-2, authorize access only to this repository, and confirm it is AVAILABLE. Copy its ARN.

## 4. Provision and deploy

The CloudFormation template retains all rubric-required default parameters but modernizes the GitHub source action and cluster authentication. The template creates a dedicated CodeBuild execution role, a separate deployment role, and namespace-scoped EKS access, instead of patching a broad system:masters mapping.

Run from the repository:

```powershell
.\deploy.ps1 -ConnectionArn '<AVAILABLE_CONNECTION_ARN>'
```

The script creates the EKS cluster with two worker nodes using eksctl, creates a random SecureString JWT_SECRET in SSM if absent, validates CloudFormation and provisions the ECR repository, encrypted artifact bucket, IAM roles, EKS access entry, CodeBuild project and CodePipeline.

If using Bash/CloudShell instead, run these commands (set CONNECTION_ARN to your authorized connection):

```bash
export AWS_DEFAULT_REGION=us-east-2
aws sts get-caller-identity
eksctl create cluster -f eks-cluster.yml
aws eks update-kubeconfig --name simple-jwt-api
kubectl get nodes
# In the AWS console, create SecureString parameter JWT_SECRET with a random value.
# Avoid printing or committing that value.
aws cloudformation validate-template --template-body file://ci-cd-codepipeline.cfn.yml
aws cloudformation deploy --template-file ci-cd-codepipeline.cfn.yml --stack-name simple-jwt-api-pipeline --capabilities CAPABILITY_NAMED_IAM --parameter-overrides ConnectionArn="$CONNECTION_ARN"
```

Check CodePipeline for a successful Source and BuildAndDeploy stage. A git push should automatically trigger the next execution. The pipeline gets JWT_SECRET from Parameter Store, passes tests before building, uses a versioned image, and creates/updates a Kubernetes Secret without logging the secret value.

## 5. Verify AWS deployment

```bash
kubectl get nodes
kubectl get deployments,pods,services
kubectl rollout status deployment/simple-jwt-api
kubectl get service simple-jwt-api -o wide
```

Wait for the external LoadBalancer hostname to appear. An AWS ELB hostname is a valid external address for this rubric. Run:

```bash
python smoke_test.py http://YOUR_REAL_ELB_HOSTNAME
```

Record the actual endpoint in the reviewer notes. Do not submit a placeholder.

## 6. Negative pipeline test

After a successful baseline, record its deployment image and pipeline execution ID. Temporarily add a failing assertion such as `assert False` inside a unit test and push that commit. Confirm the pipeline fails during pytest and the prior deployment image remains unchanged. Revert the intentional failure, push, and verify a healthy successful pipeline and endpoint again. Capture genuine build logs and results from both executions.

## 7. Cleanup

Once review is complete: delete the Service first to allow AWS to remove the load balancer; empty the pipeline artifact bucket (only the project's bucket); delete the pipeline stack, wait for deletion; delete the EKS cluster using `eksctl delete cluster -f eks-cluster.yml`; delete the project's JWT_SECRET parameter only if it was created for this project. Check ECR, CloudFormation, ELB, EC2 and S3 for residual project resources. Do not delete unrelated resources.

## Notes

- `trust.json`, `iam-role-policy.json`, and `aws-auth-patch.yml` are legacy lesson references; deployment uses the equivalent CloudFormation-managed access entry and role instead. They are not applied.
- The public load balancer exposes a demonstration HTTP service; production deployments should use TLS and real credential verification.
- Runtime and cloud verification are required before claiming rubric completion. See VALIDATION.md for the observed status.

## AWS Udacity lab deployment (performed 26 December 2026)

The lab account denied CodeConnections ListConnections, so the running deployment uses the equivalent private, versioned S3 source action defined in ci-cd-codepipeline.lab.cfn.yml. The GitHub template remains available for accounts with an authorized connection. An S3 source upload is followed by an explicit release; no GitHub automatic trigger was verified.

In AWS CloudShell, explicitly target us-east-2 (CloudShell may override AWS_DEFAULT_REGION with AWS_REGION). For a fresh deployment, create the two-node EKS cluster in that region and the SecureString JWT_SECRET in SSM as above. Create your own private, versioned source bucket, enable public-access blocking, and upload an archive containing main.py, requirements.txt, Dockerfile, test_main.py, buildspec.yml, simple_jwt_api.yml, .dockerignore, and smoke_test.py at its root as source.zip.

    aws cloudformation validate-template --region us-east-2 --template-body file://ci-cd-codepipeline.lab.cfn.yml
    aws cloudformation deploy --region us-east-2 --template-file ci-cd-codepipeline.lab.cfn.yml --stack-name simple-jwt-api-pipeline --capabilities CAPABILITY_NAMED_IAM --parameter-overrides SourceBucket=YOUR_PRIVATE_SOURCE_BUCKET
    aws codepipeline start-pipeline-execution --region us-east-2 --name simple-jwt-api-pipeline

The verified lab endpoint and numeric IP addresses are supplied separately in the Udacity submission notes, rather than published in this repository.

The endpoint is temporary and may stop responding when the Udacity lab expires. Do not submit real passwords to it. Review VALIDATION.md and evidence for the performed checks. The submitted Dockerfile and manifest enforce the numeric non-root UID 10001; no real secret is included.

