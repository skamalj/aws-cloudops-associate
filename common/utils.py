"""Shared helpers for the SafeDrive CloudOps (SOA-C03 practice) notebooks.

Typical first cell of a notebook:

    import sys; sys.path.append("..")
    from common import utils as U, catchup as C

Your own settings (AWS profile, Region ...) go in common/settings.py, not here.
"""
import io
import json
import os
import threading
import time
import urllib.error
import urllib.request

import boto3
from botocore.exceptions import ClientError

PROJECT = "soa-c03-practice"
PREFIX = "cloudops"                       # every resource is named cloudops-...
TAGS = [{"Key": "project", "Value": PROJECT}]
TAG_MAP = {"project": PROJECT}
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

from . import settings as S

# ---------------------------------------------------------------------------
# Configuration: common/settings.py wins over environment variables, which win over defaults.
# The chosen profile and Region are also written back to os.environ, so that shell commands
# started from a notebook (!aws ..., terraform, cdk) and any plain boto3 client use them too.
# ---------------------------------------------------------------------------
_KEY_VARS = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN")

PROFILE = (S.AWS_PROFILE or os.environ.get("AWS_PROFILE") or os.environ.get("AWS_DEFAULT_PROFILE") or None)
if PROFILE:
    os.environ["AWS_PROFILE"] = os.environ["AWS_DEFAULT_PROFILE"] = PROFILE
if S.AWS_PROFILE:
    for _var in _KEY_VARS:                # keys in the environment would win over a profile in the AWS CLI
        os.environ.pop(_var, None)

REGION = (S.AWS_REGION or os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
          or boto3.session.Session(profile_name=PROFILE).region_name or "us-east-1")
os.environ["AWS_REGION"] = os.environ["AWS_DEFAULT_REGION"] = REGION

session = boto3.session.Session(profile_name=PROFILE, region_name=REGION)
boto3.setup_default_session(profile_name=PROFILE, region_name=REGION)

# Second Region for cross-Region exercises (replication, disaster recovery, StackSets).
DR_REGION = (S.DR_REGION or os.environ.get("CLOUDOPS_DR_REGION")
             or ("us-west-2" if REGION != "us-west-2" else "us-east-1"))

# Costly cells (or cells that need a manual prerequisite) only run when this is True.
RUN_EXPENSIVE = (S.RUN_EXPENSIVE if S.RUN_EXPENSIVE is not None
                 else os.environ.get("RUN_EXPENSIVE", "false").lower() == "true")

INSTANCE_TYPE = S.INSTANCE_TYPE or os.environ.get("CLOUDOPS_INSTANCE_TYPE", "t3.micro")
AMI_PARAMETER = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"

_clients = {}
_cache = {}


def client(name, region=None, **kwargs):
    """Return a cached boto3 client (practice region unless `region` is given)."""
    key = (name, region, tuple(sorted(kwargs.items())))
    if key not in _clients:
        _clients[key] = session.client(name, region_name=region or REGION, **kwargs)
    return _clients[key]


def account_id():
    if "account" not in _cache:
        _cache["account"] = client("sts").get_caller_identity()["Account"]
    return _cache["account"]


def whoami():
    """Print which profile, account, identity and Regions the notebooks are using."""
    ident = client("sts").get_caller_identity()
    print("Profile:", PROFILE or "(none: default credential chain)")
    print("Account:", ident["Account"])
    print("Caller :", ident["Arn"])
    print("Region :", REGION, "| second Region:", DR_REGION)


def bucket():
    """Name of the practice bucket (created by 00_setup)."""
    return S.BUCKET or os.environ.get("CLOUDOPS_BUCKET") or f"{PREFIX}-soa-{account_id()}-{REGION}"


def s3_uri(key=""):
    return f"s3://{bucket()}/{key}"


def name_tags(name, resource_type=None):
    """Tags including a Name. With resource_type, returns EC2 TagSpecifications."""
    tags = TAGS + [{"Key": "Name", "Value": name}]
    return [{"ResourceType": resource_type, "Tags": tags}] if resource_type else tags


# ---------------------------------------------------------------------------
# State shared between notebooks:  s3://<bucket>/cloudops/state.json
# ---------------------------------------------------------------------------
STATE_KEY = f"{PREFIX}/state.json"


def load_state():
    try:
        return json.loads(client("s3").get_object(Bucket=bucket(), Key=STATE_KEY)["Body"].read())
    except ClientError:
        return {}


def save_state(**values):
    """Merge key/values into the shared state file and return the full state."""
    state = load_state()
    state.update(values)
    client("s3").put_object(Bucket=bucket(), Key=STATE_KEY, Body=json.dumps(state, indent=2))
    return state


def get_state(key, default=None):
    return load_state().get(key, default)


def drop_state(*keys):
    state = load_state()
    for k in keys:
        state.pop(k, None)
    client("s3").put_object(Bucket=bucket(), Key=STATE_KEY, Body=json.dumps(state, indent=2))


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------
def wait_until(check, ok, bad=(), delay=15, timeout=1800, label="status"):
    """Poll check() until it returns a value in `ok`; raise if it lands in `bad`."""
    start = time.time()
    while True:
        status = check()
        print(f"{label}: {status}")
        if status in ok:
            return status
        if status in bad:
            raise RuntimeError(f"{label} ended in {status}")
        if time.time() - start > timeout:
            raise TimeoutError(f"{label} still {status} after {timeout}s")
        time.sleep(delay)


def safe(fn, *args, **kwargs):
    """Run a cleanup call and print (not raise) any error, so cleanup cells always finish."""
    try:
        result = fn(*args, **kwargs)
        print("ok:", getattr(fn, "__name__", fn))
        return result
    except Exception as e:  # noqa: BLE001
        print("skipped:", getattr(fn, "__name__", fn), "-", str(e)[:150])


def exists(fn, **kwargs):
    """True if a describe/get call succeeds."""
    try:
        fn(**kwargs)
        return True
    except ClientError:
        return False


def expensive(what):
    """Use as:  if U.expensive("NAT gateway"): ...   Prints why a cell was skipped."""
    if not RUN_EXPENSIVE:
        print(f"SKIPPED ({what}). Set U.RUN_EXPENSIVE = True to run this cell.")
    return RUN_EXPENSIVE


# ---------------------------------------------------------------------------
# IAM
# ---------------------------------------------------------------------------
def ensure_role(name, services, managed=(), inline=None):
    """Create (or reuse) a service role. `services` e.g. ["lambda", "ssm"]. Returns the role ARN."""
    iam = client("iam")
    trust = {"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Action": "sts:AssumeRole",
        "Principal": {"Service": [f"{s}.amazonaws.com" for s in services]}}]}
    try:
        arn = iam.create_role(RoleName=name, AssumeRolePolicyDocument=json.dumps(trust), Tags=TAGS)["Role"]["Arn"]
        time.sleep(10)                       # IAM is eventually consistent
    except iam.exceptions.EntityAlreadyExistsException:
        arn = iam.get_role(RoleName=name)["Role"]["Arn"]
    for policy_arn in managed:
        iam.attach_role_policy(RoleName=name, PolicyArn=policy_arn)
    if inline:
        iam.put_role_policy(RoleName=name, PolicyName=f"{name}-inline", PolicyDocument=json.dumps(inline))
    return arn


def delete_role(name):
    """Detach and delete everything on a role, then the role (and a same-named instance profile)."""
    iam = client("iam")
    try:
        for p in iam.list_attached_role_policies(RoleName=name)["AttachedPolicies"]:
            iam.detach_role_policy(RoleName=name, PolicyArn=p["PolicyArn"])
        for p in iam.list_role_policies(RoleName=name)["PolicyNames"]:
            iam.delete_role_policy(RoleName=name, PolicyName=p)
        for prof in iam.list_instance_profiles_for_role(RoleName=name)["InstanceProfiles"]:
            iam.remove_role_from_instance_profile(InstanceProfileName=prof["InstanceProfileName"], RoleName=name)
            iam.delete_instance_profile(InstanceProfileName=prof["InstanceProfileName"])
        iam.delete_role(RoleName=name)
        print("deleted role:", name)
    except ClientError as e:
        print("skipped:", name, "-", str(e)[:120])


# ---------------------------------------------------------------------------
# EC2 / Systems Manager
# ---------------------------------------------------------------------------
def latest_ami():
    """Latest Amazon Linux 2023 AMI ID, from the public Systems Manager parameter."""
    return client("ssm").get_parameter(Name=AMI_PARAMETER)["Parameter"]["Value"]


def wait_ssm_online(instance_id, timeout=420):
    """Wait until Systems Manager reports the instance as a managed node that is Online."""
    ssm = client("ssm")

    def ping():
        info = ssm.describe_instance_information(
            Filters=[{"Key": "InstanceIds", "Values": [instance_id]}])["InstanceInformationList"]
        return info[0]["PingStatus"] if info else "NotRegistered"
    return wait_until(ping, ok=("Online",), delay=15, timeout=timeout, label=f"SSM {instance_id}")


def ssm_run(instance_ids, commands, timeout=300, comment="cloudops practice"):
    """Run shell commands with Systems Manager Run Command; returns {instance_id: output}."""
    ssm = client("ssm")
    ids = [instance_ids] if isinstance(instance_ids, str) else list(instance_ids)
    cmds = [commands] if isinstance(commands, str) else list(commands)
    command_id = ssm.send_command(
        InstanceIds=ids, DocumentName="AWS-RunShellScript", Comment=comment,
        Parameters={"commands": cmds, "executionTimeout": [str(timeout)]})["Command"]["CommandId"]
    out, deadline = {}, time.time() + timeout + 60
    for instance_id in ids:
        while True:
            time.sleep(3)
            try:
                inv = ssm.get_command_invocation(CommandId=command_id, InstanceId=instance_id)
            except ssm.exceptions.InvocationDoesNotExist:
                continue
            if inv["Status"] not in ("Pending", "InProgress", "Delayed") or time.time() > deadline:
                break
        text = inv["StandardOutputContent"]
        if inv["Status"] != "Success":
            text += f"\n[{inv['Status']}] {inv['StandardErrorContent']}"
        out[instance_id] = text.strip()
    return out


# ---------------------------------------------------------------------------
# CloudFormation
# ---------------------------------------------------------------------------
def stack_outputs(stack_name, region=None):
    stack = client("cloudformation", region).describe_stacks(StackName=stack_name)["Stacks"][0]
    return {o["OutputKey"]: o["OutputValue"] for o in stack.get("Outputs", [])}


def cfn_deploy(stack_name, template_body, parameters=None, capabilities=("CAPABILITY_NAMED_IAM",), region=None):
    """Create the stack, or update it if it exists; wait; return the outputs as a dict."""
    cfn = client("cloudformation", region)
    args = dict(StackName=stack_name, TemplateBody=template_body, Capabilities=list(capabilities),
                Parameters=[{"ParameterKey": k, "ParameterValue": str(v)} for k, v in (parameters or {}).items()])
    if exists(cfn.describe_stacks, StackName=stack_name):
        try:
            cfn.update_stack(**args)
            waiter = "stack_update_complete"
        except ClientError as e:
            if "No updates are to be performed" not in str(e):
                raise
            return stack_outputs(stack_name, region)
    else:
        cfn.create_stack(Tags=TAGS, **args)
        waiter = "stack_create_complete"
    cfn.get_waiter(waiter).wait(StackName=stack_name, WaiterConfig={"Delay": 10, "MaxAttempts": 180})
    return stack_outputs(stack_name, region)


def cfn_delete(stack_name, region=None, wait=True):
    cfn = client("cloudformation", region)
    safe(cfn.delete_stack, StackName=stack_name)
    if wait:
        safe(cfn.get_waiter("stack_delete_complete").wait, StackName=stack_name)


def stack_events(stack_name, only_failed=True, region=None):
    """Recent stack events as a list of dicts (the first place to look when a stack fails)."""
    events = client("cloudformation", region).describe_stack_events(StackName=stack_name)["StackEvents"]
    rows = [{"time": e["Timestamp"].strftime("%H:%M:%S"), "resource": e["LogicalResourceId"],
             "status": e["ResourceStatus"], "reason": e.get("ResourceStatusReason", "")} for e in events]
    return [r for r in rows if "FAILED" in r["status"]] if only_failed else rows


# ---------------------------------------------------------------------------
# HTTP helpers (to test the web app and to generate load)
# ---------------------------------------------------------------------------
def http_get(url, timeout=10, headers=None):
    """GET a URL; returns (status, body, headers). Errors come back as status 0."""
    try:
        req = urllib.request.Request(url, headers=headers or {})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode(errors="replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace"), dict(e.headers)
    except Exception as e:  # noqa: BLE001
        return 0, str(e), {}


def generate_load(url, seconds=60, threads=8):
    """Call a URL in a loop from several threads; returns {status_code: count}."""
    counts, lock, stop = {}, threading.Lock(), time.time() + seconds

    def worker():
        while time.time() < stop:
            status = http_get(url, timeout=15)[0]
            with lock:
                counts[status] = counts.get(status, 0) + 1
    workers = [threading.Thread(target=worker) for _ in range(threads)]
    [w.start() for w in workers]
    [w.join() for w in workers]
    return counts


# ---------------------------------------------------------------------------
# S3 convenience
# ---------------------------------------------------------------------------
def put_text(key, text):
    client("s3").put_object(Bucket=bucket(), Key=key, Body=text.encode())
    return s3_uri(key)


def read_text(key):
    return client("s3").get_object(Bucket=bucket(), Key=key)["Body"].read().decode()


def list_keys(prefix):
    pages = client("s3").get_paginator("list_objects_v2").paginate(Bucket=bucket(), Prefix=prefix)
    return [o["Key"] for p in pages for o in p.get("Contents", [])]


def read_gz_lines(key):
    """Read a gzip object (flow logs, ELB access logs, CloudTrail) as a list of text lines."""
    import gzip
    body = client("s3").get_object(Bucket=bucket(), Key=key)["Body"].read()
    return gzip.GzipFile(fileobj=io.BytesIO(body)).read().decode().splitlines()
