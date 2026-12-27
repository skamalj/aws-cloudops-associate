"""Catch-up helpers for the monitoring resources that notebook 1.1 builds step by step.

Notebook 1.1 creates these by hand (so you see every call). Later notebooks that only
need them to exist call the helpers below; each one returns at once if the resource is there.

    M.ensure_cw_agent(instance_id)   CloudWatch agent installed and configured through Systems Manager
    M.ensure_trail()                 CloudTrail trail cloudops-trail (management events, to the practice bucket)
    M.ensure_inbox(topic_arn)        SQS queue subscribed to an SNS topic, to read notifications in a notebook
    M.drain(queue_url)               read (and delete) the messages waiting in a queue
    M.run_document(...)              run a Systems Manager command document and wait for the result
    M.deploy_lambda(...)             create or update a small Python Lambda function from one source file
    M.ensure_access_log()            log group /cloudops/claims/access with its two metric filters
"""
import io
import json
import time
import zipfile

from botocore.exceptions import ClientError

from . import utils as U

AGENT_PARAMETER = "AmazonCloudWatch-cloudops-web"     # the name must start with AmazonCloudWatch-
ACCESS_LOG_GROUP = "/cloudops/claims/access"
TRAIL = "cloudops-trail"
TRAIL_PREFIX = "cloudtrail"
INBOX = "cloudops-alarm-inbox"

# Same content as scripts/cwagent-config.json written by notebook 1.1.
AGENT_CONFIG = {
    "agent": {"metrics_collection_interval": 60},
    "metrics": {
        "namespace": "CWAgent",
        "append_dimensions": {"InstanceId": "${aws:InstanceId}"},
        "aggregation_dimensions": [["InstanceId"]],
        "metrics_collected": {
            "mem": {"measurement": ["mem_used_percent"]},
            "disk": {"measurement": ["used_percent"], "resources": ["/"]},
            "procstat": [{"pattern": "/opt/cloudops/app.py", "measurement": ["pid_count"]}],
        },
    },
    "logs": {"logs_collected": {"files": {"collect_list": [{
        "file_path": "/var/log/cloudops-app/access.log",
        "log_group_name": ACCESS_LOG_GROUP,
        "log_stream_name": "{instance_id}",
        "retention_in_days": 7,
    }]}}},
}


def run_document(document, parameters, instance_ids, timeout=300):
    """Run a command document on instances; returns {instance_id: {"status", "output", "error"}}."""
    ssm = U.client("ssm")
    ids = [instance_ids] if isinstance(instance_ids, str) else list(instance_ids)
    command_id = ssm.send_command(InstanceIds=ids, DocumentName=document, Parameters=parameters,
                                  Comment="cloudops practice")["Command"]["CommandId"]
    result, deadline = {}, time.time() + timeout
    for instance_id in ids:
        while True:
            time.sleep(3)
            try:
                inv = ssm.get_command_invocation(CommandId=command_id, InstanceId=instance_id)
            except ssm.exceptions.InvocationDoesNotExist:
                continue
            if inv["Status"] not in ("Pending", "InProgress", "Delayed") or time.time() > deadline:
                break
        result[instance_id] = {"status": inv["Status"], "output": inv["StandardOutputContent"].strip(),
                               "error": inv["StandardErrorContent"].strip()}
    return result


def ensure_cw_agent(instance_id, force=False):
    """Install the CloudWatch agent with AWS-ConfigureAWSPackage and configure it from Parameter Store."""
    ssm = U.client("ssm")
    present = U.exists(ssm.get_parameter, Name=AGENT_PARAMETER)
    if not present:
        ssm.put_parameter(Name=AGENT_PARAMETER, Type="String", Value=json.dumps(AGENT_CONFIG, indent=1),
                          Description="CloudWatch agent configuration for the claims portal")
    if present and not force:
        status = run_document("AmazonCloudWatch-ManageAgent", {"action": ["status"], "mode": ["ec2"]}, instance_id)
        if '"running"' in status[instance_id]["output"]:
            return AGENT_PARAMETER
    run_document("AWS-ConfigureAWSPackage", {"action": ["Install"], "name": ["AmazonCloudWatchAgent"]}, instance_id)
    run_document("AmazonCloudWatch-ManageAgent", {
        "action": ["configure"], "mode": ["ec2"], "optionalConfigurationSource": ["ssm"],
        "optionalConfigurationLocation": [AGENT_PARAMETER], "optionalRestart": ["yes"]}, instance_id)
    return AGENT_PARAMETER


def trail_bucket_statements():
    """The two bucket policy statements CloudTrail needs to deliver log files to the practice bucket."""
    bucket, account = U.bucket(), U.account_id()
    trail_arn = f"arn:aws:cloudtrail:{U.REGION}:{account}:trail/{TRAIL}"
    service = {"Service": "cloudtrail.amazonaws.com"}
    return [
        {"Sid": "CloudOpsTrailAclCheck", "Effect": "Allow", "Principal": service, "Action": "s3:GetBucketAcl",
         "Resource": f"arn:aws:s3:::{bucket}", "Condition": {"StringEquals": {"aws:SourceArn": trail_arn}}},
        {"Sid": "CloudOpsTrailWrite", "Effect": "Allow", "Principal": service, "Action": "s3:PutObject",
         "Resource": f"arn:aws:s3:::{bucket}/{TRAIL_PREFIX}/AWSLogs/{account}/*",
         "Condition": {"StringEquals": {"s3:x-amz-acl": "bucket-owner-full-control", "aws:SourceArn": trail_arn}}},
    ]


def merge_bucket_policy(statements):
    """Add statements to the practice bucket policy (replacing statements that have the same Sid)."""
    s3 = U.client("s3")
    try:
        policy = json.loads(s3.get_bucket_policy(Bucket=U.bucket())["Policy"])
    except ClientError:
        policy = {"Version": "2012-10-17", "Statement": []}
    sids = {s["Sid"] for s in statements}
    policy["Statement"] = [s for s in policy["Statement"] if s.get("Sid") not in sids] + statements
    s3.put_bucket_policy(Bucket=U.bucket(), Policy=json.dumps(policy))
    return policy


def ensure_trail():
    """A multi-Region trail that records management events to s3://<bucket>/cloudtrail/. Returns its name."""
    ct = U.client("cloudtrail")
    if not U.exists(ct.get_trail, Name=TRAIL):
        merge_bucket_policy(trail_bucket_statements())
        time.sleep(5)
        ct.create_trail(Name=TRAIL, S3BucketName=U.bucket(), S3KeyPrefix=TRAIL_PREFIX, IsMultiRegionTrail=True,
                        EnableLogFileValidation=True, TagsList=U.TAGS)
    if not ct.get_trail_status(Name=TRAIL)["IsLogging"]:
        ct.start_logging(Name=TRAIL)
    return TRAIL


def ensure_inbox(topic_arn, name=INBOX):
    """An SQS queue subscribed to the topic (raw message delivery). Returns the queue URL."""
    sqs, sns = U.client("sqs"), U.client("sns")
    url = sqs.create_queue(QueueName=name, tags=U.TAG_MAP)["QueueUrl"]
    arn = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    policy = {"Version": "2012-10-17", "Statement": [{
        "Sid": "AllowTopic", "Effect": "Allow", "Principal": {"Service": "sns.amazonaws.com"},
        "Action": "sqs:SendMessage", "Resource": arn, "Condition": {"ArnEquals": {"aws:SourceArn": topic_arn}}}]}
    sqs.set_queue_attributes(QueueUrl=url, Attributes={"Policy": json.dumps(policy)})
    sns.subscribe(TopicArn=topic_arn, Protocol="sqs", Endpoint=arn, Attributes={"RawMessageDelivery": "true"})
    return url


def drain(queue_url, seconds=10, delete=True):
    """Receive the messages waiting in a queue (long polling); returns a list of message bodies."""
    sqs, bodies, deadline = U.client("sqs"), [], time.time() + seconds
    while time.time() < deadline:
        res = sqs.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=10, WaitTimeSeconds=5,
                                  MessageAttributeNames=["All"])
        for m in res.get("Messages", []):
            bodies.append(m["Body"])
            if delete:
                sqs.delete_message(QueueUrl=queue_url, ReceiptHandle=m["ReceiptHandle"])
    return bodies


def deploy_lambda(name, source_file, role_arn, env=None, timeout=30):
    """Create (or update the code of) a Python function from one file; the handler is handler.handler."""
    lam, buf = U.client("lambda"), io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.write(source_file, "handler.py")
    for attempt in range(6):                   # a role created seconds ago may not be assumable yet
        try:
            lam.create_function(FunctionName=name, Runtime="python3.13", Role=role_arn, Handler="handler.handler",
                                Timeout=timeout, Code={"ZipFile": buf.getvalue()}, Tags=U.TAG_MAP,
                                Environment={"Variables": env or {}})
            break
        except lam.exceptions.ResourceConflictException:
            lam.update_function_code(FunctionName=name, ZipFile=buf.getvalue())
            lam.get_waiter("function_updated_v2").wait(FunctionName=name)
            lam.update_function_configuration(FunctionName=name, Environment={"Variables": env or {}})
            break
        except lam.exceptions.InvalidParameterValueException:
            if attempt == 5:
                raise
            time.sleep(10)
    lam.get_waiter("function_active_v2").wait(FunctionName=name)
    lam.get_waiter("function_updated_v2").wait(FunctionName=name)
    return lam.get_function(FunctionName=name)["Configuration"]["FunctionArn"]


def ensure_access_log():
    """Log group for the portal's access log, with the two metric filters created in notebook 1.1a."""
    logs = U.client("logs")
    if not logs.describe_log_groups(logGroupNamePrefix=ACCESS_LOG_GROUP)["logGroups"]:
        logs.create_log_group(logGroupName=ACCESS_LOG_GROUP, tags=U.TAG_MAP)
        logs.put_retention_policy(logGroupName=ACCESS_LOG_GROUP, retentionInDays=7)
    logs.put_metric_filter(
        logGroupName=ACCESS_LOG_GROUP, filterName="cloudops-5xx", filterPattern="{ $.status >= 500 }",
        metricTransformations=[{"metricName": "Http5xx", "metricNamespace": "CloudOps/Claims",
                                "metricValue": "1", "defaultValue": 0, "unit": "Count"}])
    logs.put_metric_filter(
        logGroupName=ACCESS_LOG_GROUP, filterName="cloudops-latency", filterPattern="{ $.ms >= 0 }",
        metricTransformations=[{"metricName": "RequestLatencyMs", "metricNamespace": "CloudOps/Claims",
                                "metricValue": "$.ms", "unit": "Milliseconds", "dimensions": {"Path": "$.path"}}])
    return ACCESS_LOG_GROUP
