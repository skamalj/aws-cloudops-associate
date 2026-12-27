"""Network troubleshooting lab shared by notebooks 5.3a and 5.3b.

    N.ensure_lab()       two small VPCs (stack cloudops-tshoot-lab) and three test instances
    N.ensure_peering()   VPC peering between the two lab VPCs, with routes on both sides
    N.ensure_cdn()       CloudFront distribution cloudops-cdn in front of the load balancer and the bucket

Every function is idempotent, like the ones in catchup.py. Nothing here changes the base VPC.
"""
import os
import time

from botocore.exceptions import ClientError

from . import catchup as C
from . import utils as U

LAB_STACK = "cloudops-tshoot-lab"
CIDR_A, CIDR_B = "10.40.0.0/16", "10.41.0.0/16"
PEERING_NAME = "cloudops-tshoot-a-b"
CDN_COMMENT = "cloudops-cdn"
OAC_NAME = "cloudops-cdn-oac"
SITE_PREFIX = "cloudops/site"                    # S3 origin path: /static/x -> cloudops/site/static/x
BROKEN_ORIGIN = "cloudops-missing-origin.example.com"   # a host name that does not exist (for the 502 exercise)
# cache policies: name -> (min TTL, default TTL, max TTL, everything in the cache key?)
CACHE_POLICIES = {
    "cloudops-cache-key-everything": (0, 60, 300, True),
    "cloudops-cache-key-minimal": (0, 60, 300, False),
    "cloudops-cache-min60": (60, 60, 300, False),
}

_HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------------------
# The two lab VPCs and the three instances
# ---------------------------------------------------------------------------
def _launch(name, subnet, sg):
    """Find or launch one lab instance that runs the claims portal on port 80."""
    ec2 = U.client("ec2")
    instance_id = C.find_instance(name)
    if not instance_id:
        instance_id = ec2.run_instances(
            ImageId=U.latest_ami(), InstanceType=U.INSTANCE_TYPE, MinCount=1, MaxCount=1,
            SubnetId=subnet, SecurityGroupIds=[sg], IamInstanceProfile={"Name": C.ensure_instance_profile()},
            UserData=C.user_data(), MetadataOptions={"HttpTokens": "required"},
            TagSpecifications=U.name_tags(name, "instance") + U.name_tags(name, "volume"))["Instances"][0]["InstanceId"]
    return instance_id


def ensure_lab():
    """VPC A (public + private subnet, internet gateway) and VPC B (private subnet), plus
    cloudops-tshoot-client (public subnet A), cloudops-tshoot-server-a and cloudops-tshoot-server-b."""
    ec2, cfn = U.client("ec2"), U.client("cloudformation")
    if U.exists(cfn.describe_stacks, StackName=LAB_STACK):
        out = U.stack_outputs(LAB_STACK)
    else:
        with open(os.path.join(_HERE, "templates", "tshoot_network.yaml")) as f:
            out = U.cfn_deploy(LAB_STACK, f.read())
    lab = {"vpc_a": out["VpcA"], "vpc_b": out["VpcB"], "cidr_a": CIDR_A, "cidr_b": CIDR_B,
           "igw_a": out["InternetGatewayA"], "public_subnet_a": out["PublicSubnetA"],
           "private_subnet_a": out["PrivateSubnetA"], "private_subnet_b": out["PrivateSubnetB"],
           "public_rt_a": out["PublicRouteTableA"], "private_rt_a": out["PrivateRouteTableA"],
           "rt_b": out["RouteTableB"], "client_sg": out["ClientSecurityGroup"],
           "server_sg_a": out["ServerSecurityGroupA"], "server_sg_b": out["ServerSecurityGroupB"]}
    lab["client"] = _launch("cloudops-tshoot-client", lab["public_subnet_a"], lab["client_sg"])
    lab["server_a"] = _launch("cloudops-tshoot-server-a", lab["private_subnet_a"], lab["server_sg_a"])
    lab["server_b"] = _launch("cloudops-tshoot-server-b", lab["private_subnet_b"], lab["server_sg_b"])
    ids = [lab["client"], lab["server_a"], lab["server_b"]]
    ec2.get_waiter("instance_running").wait(InstanceIds=ids)
    found = {i["InstanceId"]: i for r in ec2.describe_instances(InstanceIds=ids)["Reservations"] for i in r["Instances"]}
    for key in ("client", "server_a", "server_b"):
        lab[key + "_ip"] = found[lab[key]]["PrivateIpAddress"]
        lab[key + "_eni"] = found[lab[key]]["NetworkInterfaces"][0]["NetworkInterfaceId"]
    lab["client_public_ip"] = found[lab["client"]].get("PublicIpAddress")
    U.wait_ssm_online(lab["client"])
    return lab


def set_route(route_table_id, cidr, **target):
    """Create a route, or replace it if the destination already exists. target e.g. TransitGatewayId=..."""
    ec2 = U.client("ec2")
    try:
        ec2.create_route(RouteTableId=route_table_id, DestinationCidrBlock=cidr, **target)
    except ClientError as e:
        if "RouteAlreadyExists" not in str(e):
            raise
        ec2.replace_route(RouteTableId=route_table_id, DestinationCidrBlock=cidr, **target)


def find_peering():
    """ID of the active (or pending) peering connection between the lab VPCs, or None."""
    res = U.client("ec2").describe_vpc_peering_connections(Filters=[
        {"Name": "tag:Name", "Values": [PEERING_NAME]},
        {"Name": "status-code", "Values": ["active", "pending-acceptance", "provisioning"]}])
    ids = [p["VpcPeeringConnectionId"] for p in res["VpcPeeringConnections"]]
    return ids[0] if ids else None


def ensure_peering(lab, routes=True):
    """Peering connection VPC A <-> VPC B. With routes=True both sides get a route through it."""
    ec2 = U.client("ec2")
    pcx_id = find_peering()
    if not pcx_id:
        pcx_id = ec2.create_vpc_peering_connection(
            VpcId=lab["vpc_a"], PeerVpcId=lab["vpc_b"],
            TagSpecifications=U.name_tags(PEERING_NAME, "vpc-peering-connection")
        )["VpcPeeringConnection"]["VpcPeeringConnectionId"]
        ec2.get_waiter("vpc_peering_connection_exists").wait(VpcPeeringConnectionIds=[pcx_id])
        ec2.accept_vpc_peering_connection(VpcPeeringConnectionId=pcx_id)
    U.wait_until(lambda: ec2.describe_vpc_peering_connections(
        VpcPeeringConnectionIds=[pcx_id])["VpcPeeringConnections"][0]["Status"]["Code"],
        ok=("active",), bad=("failed", "rejected", "expired", "deleted"), delay=5, label="peering")
    if routes:
        set_route(lab["public_rt_a"], CIDR_B, VpcPeeringConnectionId=pcx_id)
        set_route(lab["rt_b"], CIDR_A, VpcPeeringConnectionId=pcx_id)
    return pcx_id


# ---------------------------------------------------------------------------
# CloudFront distribution cloudops-cdn
# ---------------------------------------------------------------------------
def _cache_policy(name):
    """Find or create one of the practice cache policies. Returns its ID."""
    cf = U.client("cloudfront")
    for item in cf.list_cache_policies(Type="custom")["CachePolicyList"].get("Items", []):
        if item["CachePolicy"]["CachePolicyConfig"]["Name"] == name:
            return item["CachePolicy"]["Id"]
    min_ttl, default_ttl, max_ttl, everything = CACHE_POLICIES[name]
    headers = {"HeaderBehavior": "none"}
    if everything:
        headers = {"HeaderBehavior": "whitelist", "Headers": {"Quantity": 1, "Items": ["User-Agent"]}}
    return cf.create_cache_policy(CachePolicyConfig={
        "Name": name, "Comment": "SafeDrive CloudOps practice",
        "MinTTL": min_ttl, "DefaultTTL": default_ttl, "MaxTTL": max_ttl,
        "ParametersInCacheKeyAndForwardedToOrigin": {
            "EnableAcceptEncodingGzip": True, "EnableAcceptEncodingBrotli": True,
            "HeadersConfig": headers,
            "CookiesConfig": {"CookieBehavior": "all" if everything else "none"},
            "QueryStringsConfig": {"QueryStringBehavior": "all" if everything else "none"}}})["CachePolicy"]["Id"]


def _origin_access_control():
    cf = U.client("cloudfront")
    for item in cf.list_origin_access_controls()["OriginAccessControlList"].get("Items", []):
        if item["Name"] == OAC_NAME:
            return item["Id"]
    return cf.create_origin_access_control(OriginAccessControlConfig={
        "Name": OAC_NAME, "Description": "SafeDrive CloudOps practice", "SigningProtocol": "sigv4",
        "SigningBehavior": "always", "OriginAccessControlOriginType": "s3"})["OriginAccessControl"]["Id"]


def find_cdn():
    """Summary of the distribution whose comment is cloudops-cdn, or None."""
    for d in U.client("cloudfront").list_distributions().get("DistributionList", {}).get("Items", []):
        if d["Comment"] == CDN_COMMENT:
            return d
    return None


def _custom_origin(origin_id, domain):
    return {"Id": origin_id, "DomainName": domain, "CustomOriginConfig": {
        "HTTPPort": 80, "HTTPSPort": 443, "OriginProtocolPolicy": "http-only"}}


def _behavior(origin_id, policy_id, pattern=None):
    behavior = {"TargetOriginId": origin_id, "ViewerProtocolPolicy": "allow-all", "CachePolicyId": policy_id,
                "Compress": True}
    if pattern:
        behavior["PathPattern"] = pattern
    return behavior


def ensure_cdn():
    """CloudFront distribution in front of cloudops-alb (default), the practice bucket (/static/*), with
    deliberate problems for the caching exercises. Returns a dict; does not wait for deployment."""
    cf = U.client("cloudfront")
    policies = {name: _cache_policy(name) for name in CACHE_POLICIES}
    oac_id = _origin_access_control()
    dist = find_cdn()
    if not dist:
        alb_dns = C.ensure_web_tier()["alb_dns"]
        optimized = "658327ea-f89d-4fab-a63d-7e88639e58f6"      # managed policy CachingOptimized
        s3_origin = {"Id": "s3-site", "DomainName": f"{U.bucket()}.s3.{U.REGION}.amazonaws.com",
                     "OriginPath": "/" + SITE_PREFIX, "S3OriginConfig": {"OriginAccessIdentity": ""},
                     "OriginAccessControlId": oac_id}
        behaviors = [_behavior("s3-site", optimized, "/static/*"),
                     _behavior("alb", policies["cloudops-cache-min60"], "/health"),
                     _behavior("broken", policies["cloudops-cache-key-minimal"], "/broken-origin/*")]
        dist = cf.create_distribution(DistributionConfig={
            "CallerReference": f"cloudops-{int(time.time())}", "Comment": CDN_COMMENT, "Enabled": True,
            "PriceClass": "PriceClass_100",
            "Origins": {"Quantity": 3, "Items": [_custom_origin("alb", alb_dns), s3_origin,
                                                 _custom_origin("broken", BROKEN_ORIGIN)]},
            "DefaultCacheBehavior": _behavior("alb", policies["cloudops-cache-key-everything"]),
            "CacheBehaviors": {"Quantity": len(behaviors), "Items": behaviors},
            "CustomErrorResponses": {"Quantity": 1, "Items": [{"ErrorCode": 404, "ErrorCachingMinTTL": 120}]},
        })["Distribution"]
    cdn = {"id": dist["Id"], "arn": dist["ARN"], "domain": dist["DomainName"], "url": "http://" + dist["DomainName"],
           "oac_id": oac_id, "policies": policies}
    U.save_state(cdn_id=cdn["id"], cdn_domain=cdn["domain"])
    return cdn


def wait_cdn(distribution_id):
    """Wait until the distribution status is Deployed (a few minutes after each change)."""
    cf = U.client("cloudfront")
    return U.wait_until(lambda: cf.get_distribution(Id=distribution_id)["Distribution"]["Status"],
                        ok=("Deployed",), delay=30, timeout=1800, label="distribution")
