# Run from the repository root after installing AWS CLI v2, eksctl, kubectl, and Git.
# Existing AWS environment credentials or an AWS CLI profile are used.
param(
    [Parameter(Mandatory=$true)][string]$ConnectionArn,
    [string]$Region = 'us-east-2',
    [string]$Cluster = 'simple-jwt-api',
    [string]$Stack = 'simple-jwt-api-pipeline',
    [string]$GitHubUser = 'AbdelrhmanMotaw3',
    [string]$GitSourceRepo = 'cd0157-Server-Deployment-and-Containerization',
    [string]$GitBranch = 'main'
)
$ErrorActionPreference = 'Stop'
function Run([string]$Command, [string[]]$Arguments) {
    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Command failed (exit $LASTEXITCODE)" }
}
if ($Region -ne 'us-east-2' -or $Cluster -ne 'simple-jwt-api') {
    throw 'Update eks-cluster.yml and matching deployment settings before changing the region or cluster.'
}
foreach ($tool in @('aws','eksctl','kubectl')) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "$tool is not installed." }
}
Run aws @('sts','get-caller-identity','--region',$Region)
$status = & aws codeconnections get-connection --connection-arn $ConnectionArn --region $Region --query Connection.ConnectionStatus --output text
if ($LASTEXITCODE -ne 0 -or $status -ne 'AVAILABLE') { throw 'Authorize the GitHub CodeConnections connection before deploying.' }
Run aws @('cloudformation','validate-template','--template-body','file://ci-cd-codepipeline.cfn.yml','--region',$Region)
$clusterStatus = & aws eks describe-cluster --name $Cluster --region $Region --query cluster.status --output text 2>$null
if ($LASTEXITCODE -ne 0) {
    Run eksctl @('create','cluster','-f','eks-cluster.yml')
} elseif ($clusterStatus -ne 'ACTIVE') {
    throw "Cluster exists but is $clusterStatus; inspect it before proceeding."
}
Run aws @('eks','update-kubeconfig','--name',$Cluster,'--region',$Region)
Run kubectl @('get','nodes')
# Do not overwrite an existing secret. Create a cryptographically random one only if absent.
$parameter = & aws ssm get-parameter --name JWT_SECRET --region $Region --query Parameter.Name --output text 2>$null
if ($LASTEXITCODE -ne 0) {
    $random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $bytes = New-Object byte[] 48
    $random.GetBytes($bytes)
    $secret = [Convert]::ToBase64String($bytes)
    # AWS CLI reads the request from a temporary file, not a command argument containing the secret.
    $payload = @{Name='JWT_SECRET';Value=$secret;Type='SecureString'} | ConvertTo-Json -Compress
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ("jwt-" + [Guid]::NewGuid().ToString() + ".json")
    try {
        [IO.File]::WriteAllText($tmp,$payload,[Text.UTF8Encoding]::new($false))
        Run aws @('ssm','put-parameter','--cli-input-json',("file://"+$tmp),'--region',$Region)
    } finally {
        Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
        $secret = $null; $payload = $null; $random.Dispose()
    }
}
Run aws @('cloudformation','deploy','--stack-name',$Stack,'--template-file','ci-cd-codepipeline.cfn.yml','--capabilities','CAPABILITY_NAMED_IAM','--region',$Region,'--parameter-overrides',("EksClusterName="+$Cluster),("GitHubUser="+$GitHubUser),("GitSourceRepo="+$GitSourceRepo),("GitBranch="+$GitBranch),("ConnectionArn="+$ConnectionArn))
Run aws @('codepipeline','get-pipeline-state','--name',$Stack,'--region',$Region)
Write-Host 'After the pipeline succeeds, run kubectl get service simple-jwt-api and smoke_test.py against the ELB URL.'
