"""Catch-up helpers: build the shared SafeDrive infrastructure a notebook depends on.

Every ensure_* function is idempotent: it returns what already exists, otherwise it
creates it and records it in the shared state file. This lets you open any notebook
directly without running the earlier ones.

    C.ensure_network()        base VPC (CloudFormation stack cloudops-base-network)
    C.ensure_web_instance()   one EC2 instance running the claims portal (cloudops-web-1)
    C.ensure_web_tier()       load balancer + Auto Scaling group running the claims portal
    C.ensure_database()       RDS for PostgreSQL instance (cloudops-db)
    C.ensure_alert_topic()    SNS topic for operational alerts (cloudops-alerts)
"""
import base64
import hashlib
import json
import os
import time

from botocore.exceptions import ClientError

from . import utils as U

NETWORK_STACK = "cloudops-base-network"
EC2_ROLE = "cloudops-ec2-role"
LAMBDA_ROLE = "cloudops-lambda-role"
WEB_INSTANCE = "cloudops-web-1"
LAUNCH_TEMPLATE = "cloudops-web-lt"
ASG = "cloudops-web-asg"
ALB = "cloudops-alb"
TARGET_GROUP = "cloudops-web-tg"
DB_INSTANCE = "cloudops-db"
DB_SUBNET_GROUP = "cloudops-db-subnets"
ALERT_TOPIC = "cloudops-alerts"

_HERE = os.path.dirname(os.path.abspath(__file__))


def _read(*parts):
    with open(os.path.join(_HERE, *parts)) as f:
        return f.read()


# ---------------------------------------------------------------------------
# Bucket and network
# ---------------------------------------------------------------------------
def ensure_bucket():
    """The practice bucket (state file, logs, artifacts)."""
    s3, name = U.client("s3"), U.bucket()
    if not U.exists(s3.head_bucket, Bucket=name):
        if U.REGION == "us-east-1":
            s3.create_bucket(Bucket=name)
        else:
            s3.create_bucket(Bucket=name, CreateBucketConfiguration={"LocationConstraint": U.REGION})
        s3.put_bucket_tagging(Bucket=name, Tagging={"TagSet": U.TAGS})
    return name


def ensure_network():
    """Base VPC: 2 public and 2 private subnets in 2 AZs, three security groups. Returns a dict."""
    state = U.load_state() if U.exists(U.client("s3").head_bucket, Bucket=U.bucket()) else {}
    if state.get("vpc_id") and U.exists(U.client("cloudformation").describe_stacks, StackName=NETWORK_STACK):
        return network()
    ensure_bucket()
    out = U.cfn_deploy(NETWORK_STACK, _read("templates", "base_network.yaml"))
    U.save_state(vpc_id=out["VpcId"], vpc_cidr=out["VpcCidr"],
                 public_subnets=out["PublicSubnets"].split(","), private_subnets=out["PrivateSubnets"].split(","),
                 public_route_table=out["PublicRouteTable"], private_route_table=out["PrivateRouteTable"],
                 alb_sg=out["AlbSecurityGroup"], web_sg=out["WebSecurityGroup"], db_sg=out["DbSecurityGroup"])
    return network()


def network():
    """The network values from the state file as a dict."""
    keys = ["vpc_id", "vpc_cidr", "public_subnets", "private_subnets", "public_route_table",
            "private_route_table", "alb_sg", "web_sg", "db_sg"]
    state = U.load_state()
    return {k: state.get(k) for k in keys}


# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------
def ensure_instance_profile():
    """Instance profile for the web instances: Systems Manager + CloudWatch agent + read the bucket."""
    iam = U.client("iam")
    inline = {"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Action": ["s3:GetObject", "s3:ListBucket", "s3:PutObject"],
        "Resource": [f"arn:aws:s3:::{U.bucket()}", f"arn:aws:s3:::{U.bucket()}/*"]}]}
    U.ensure_role(EC2_ROLE, ["ec2"], inline=inline, managed=[
        "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore",
        "arn:aws:iam::aws:policy/CloudWatchAgentServerPolicy"])
    try:
        iam.create_instance_profile(InstanceProfileName=EC2_ROLE, Tags=U.TAGS)
        iam.add_role_to_instance_profile(InstanceProfileName=EC2_ROLE, RoleName=EC2_ROLE)
        time.sleep(15)                     # a new profile needs a moment before EC2 accepts it
    except iam.exceptions.EntityAlreadyExistsException:
        pass
    return EC2_ROLE


def ensure_lambda_role(extra_actions=()):
    """A basic Lambda execution role (CloudWatch Logs), plus optional extra actions on all resources."""
    arn = U.ensure_role(LAMBDA_ROLE, ["lambda"], managed=[
        "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"])
    if extra_actions:
        # One inline policy per distinct set of actions, so notebooks add to the role
        # instead of replacing what another notebook granted.
        actions = sorted(extra_actions)
        suffix = hashlib.sha1(",".join(actions).encode()).hexdigest()[:8]
        policy = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": actions, "Resource": "*"}]}
        U.client("iam").put_role_policy(RoleName=LAMBDA_ROLE, PolicyName=f"cloudops-lambda-extra-{suffix}",
                                        PolicyDocument=json.dumps(policy))
    return arn


# ---------------------------------------------------------------------------
# The claims portal: one instance, and a load-balanced Auto Scaling group
# ---------------------------------------------------------------------------
def user_data(version="v1"):
    """Shell script that installs the claims portal (common/app/app.py) as a systemd service."""
    return f"""#!/bin/bash
mkdir -p /opt/cloudops /var/log/cloudops-app
cat > /opt/cloudops/app.py <<'PYEOF'
{_read("app", "app.py")}
PYEOF
cat > /etc/systemd/system/cloudops-app.service <<'UNIT'
[Unit]
Description=SafeDrive claims portal
After=network-online.target
[Service]
Environment=APP_VERSION={version}
ExecStart=/usr/bin/python3 /opt/cloudops/app.py
Restart=always
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now cloudops-app
"""


def find_instance(name=WEB_INSTANCE):
    """Instance ID of a running or stopped instance with this Name tag, or None."""
    res = U.client("ec2").describe_instances(Filters=[
        {"Name": "tag:Name", "Values": [name]},
        {"Name": "instance-state-name", "Values": ["pending", "running", "stopping", "stopped"]}])
    ids = [i["InstanceId"] for r in res["Reservations"] for i in r["Instances"]]
    return ids[0] if ids else None


def ensure_web_instance(name=WEB_INSTANCE, instance_type=None, wait_ssm=True):
    """One EC2 instance (Amazon Linux 2023) in a public subnet running the claims portal."""
    ec2 = U.client("ec2")
    instance_id = find_instance(name)
    if not instance_id:
        net, profile = ensure_network(), ensure_instance_profile()
        args = dict(
            ImageId=U.latest_ami(), InstanceType=instance_type or U.INSTANCE_TYPE, MinCount=1, MaxCount=1,
            SubnetId=net["public_subnets"][0], SecurityGroupIds=[net["web_sg"]],
            IamInstanceProfile={"Name": profile}, UserData=user_data(),
            MetadataOptions={"HttpTokens": "required"},
            TagSpecifications=U.name_tags(name, "instance") + U.name_tags(name, "volume"))
        for attempt in range(6):           # the instance profile can take a few seconds to appear
            try:
                instance_id = ec2.run_instances(**args)["Instances"][0]["InstanceId"]
                break
            except ClientError as e:
                if "Invalid IAM Instance Profile" not in str(e) or attempt == 5:
                    raise
                time.sleep(10)
    ec2.get_waiter("instance_running").wait(InstanceIds=[instance_id])
    if name == WEB_INSTANCE:
        U.save_state(web_instance_id=instance_id)
    if wait_ssm:
        U.wait_ssm_online(instance_id)
    return instance_id


def ensure_launch_template():
    """Launch template for the Auto Scaling group (same AMI, profile and user data as the instance)."""
    ec2 = U.client("ec2")
    if U.exists(ec2.describe_launch_templates, LaunchTemplateNames=[LAUNCH_TEMPLATE]):
        return LAUNCH_TEMPLATE
    net, profile = ensure_network(), ensure_instance_profile()
    ec2.create_launch_template(
        LaunchTemplateName=LAUNCH_TEMPLATE, TagSpecifications=U.name_tags(LAUNCH_TEMPLATE, "launch-template"),
        LaunchTemplateData={
            "ImageId": U.latest_ami(), "InstanceType": U.INSTANCE_TYPE,
            "IamInstanceProfile": {"Name": profile}, "SecurityGroupIds": [net["web_sg"]],
            "UserData": base64.b64encode(user_data().encode()).decode(),
            "MetadataOptions": {"HttpTokens": "required"},
            "TagSpecifications": U.name_tags("cloudops-web-asg", "instance")})
    return LAUNCH_TEMPLATE


def ensure_web_tier(min_size=2, max_size=4):
    """Application Load Balancer + target group + Auto Scaling group. Returns a dict with names and DNS."""
    elb, asg = U.client("elbv2"), U.client("autoscaling")
    net, template = ensure_network(), ensure_launch_template()
    try:
        lb = elb.describe_load_balancers(Names=[ALB])["LoadBalancers"][0]
    except ClientError:
        lb = elb.create_load_balancer(Name=ALB, Subnets=net["public_subnets"], SecurityGroups=[net["alb_sg"]],
                                      Scheme="internet-facing", Type="application", Tags=U.TAGS)["LoadBalancers"][0]
    try:
        tg = elb.describe_target_groups(Names=[TARGET_GROUP])["TargetGroups"][0]
    except ClientError:
        tg = elb.create_target_group(
            Name=TARGET_GROUP, Protocol="HTTP", Port=80, VpcId=net["vpc_id"], TargetType="instance",
            HealthCheckPath="/health", HealthCheckIntervalSeconds=15, HealthyThresholdCount=2,
            UnhealthyThresholdCount=2, Tags=U.TAGS)["TargetGroups"][0]
    if not elb.describe_listeners(LoadBalancerArn=lb["LoadBalancerArn"])["Listeners"]:
        elb.create_listener(LoadBalancerArn=lb["LoadBalancerArn"], Protocol="HTTP", Port=80,
                            DefaultActions=[{"Type": "forward", "TargetGroupArn": tg["TargetGroupArn"]}])
    if not asg.describe_auto_scaling_groups(AutoScalingGroupNames=[ASG])["AutoScalingGroups"]:
        asg.create_auto_scaling_group(
            AutoScalingGroupName=ASG, LaunchTemplate={"LaunchTemplateName": template, "Version": "$Latest"},
            MinSize=min_size, MaxSize=max_size, DesiredCapacity=min_size,
            VPCZoneIdentifier=",".join(net["public_subnets"]), TargetGroupARNs=[tg["TargetGroupArn"]],
            HealthCheckType="ELB", HealthCheckGracePeriod=120,
            Tags=[{"Key": "project", "Value": U.PROJECT, "PropagateAtLaunch": True}])
    elb.get_waiter("load_balancer_available").wait(LoadBalancerArns=[lb["LoadBalancerArn"]])
    tier = {"alb_arn": lb["LoadBalancerArn"], "alb_dns": lb["DNSName"], "alb_zone_id": lb["CanonicalHostedZoneId"],
            "target_group_arn": tg["TargetGroupArn"], "asg_name": ASG, "launch_template": template}
    U.save_state(**tier)
    return tier


def wait_web_tier(timeout=420):
    """Wait until the load balancer answers /health with 200. Returns the base URL."""
    url = f"http://{U.get_state('alb_dns')}"
    U.wait_until(lambda: U.http_get(url + "/health", timeout=5)[0], ok=(200,), delay=15,
                 timeout=timeout, label="load balancer /health")
    return url


# ---------------------------------------------------------------------------
# Alerts and database
# ---------------------------------------------------------------------------
def ensure_alert_topic():
    """SNS topic for operational alerts. Returns the topic ARN."""
    arn = U.client("sns").create_topic(Name=ALERT_TOPIC, Tags=U.TAGS)["TopicArn"]   # idempotent
    U.save_state(alert_topic_arn=arn)
    return arn


def ensure_database(wait=True):
    """RDS for PostgreSQL (db.t4g.micro, single-AZ, private subnets). Takes about 10 minutes the first time."""
    rds = U.client("rds")
    if not U.exists(rds.describe_db_instances, DBInstanceIdentifier=DB_INSTANCE):
        net = ensure_network()
        if not U.exists(rds.describe_db_subnet_groups, DBSubnetGroupName=DB_SUBNET_GROUP):
            rds.create_db_subnet_group(DBSubnetGroupName=DB_SUBNET_GROUP, SubnetIds=net["private_subnets"],
                                       DBSubnetGroupDescription="SafeDrive private subnets", Tags=U.TAGS)
        rds.create_db_instance(
            DBInstanceIdentifier=DB_INSTANCE, Engine="postgres", DBInstanceClass="db.t4g.micro",
            AllocatedStorage=20, StorageType="gp3", DBName="claims", MasterUsername="cloudops",
            ManageMasterUserPassword=True, DBSubnetGroupName=DB_SUBNET_GROUP,
            VpcSecurityGroupIds=[net["db_sg"]], PubliclyAccessible=False, MultiAZ=False,
            BackupRetentionPeriod=1, DeletionProtection=False, Tags=U.TAGS)
    if wait:
        rds.get_waiter("db_instance_available").wait(
            DBInstanceIdentifier=DB_INSTANCE, WaiterConfig={"Delay": 30, "MaxAttempts": 60})
    db = rds.describe_db_instances(DBInstanceIdentifier=DB_INSTANCE)["DBInstances"][0]
    U.save_state(db_instance_id=DB_INSTANCE, db_endpoint=db.get("Endpoint", {}).get("Address"))
    return DB_INSTANCE
