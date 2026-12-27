"""Your settings for the practice notebooks. EDIT THIS FILE; every notebook picks it up.

Each notebook starts with `from common import utils as U`, and `utils` reads this file first.
A value set here **overrides** the matching environment variable. Leave a value as None to
fall back to the environment variable, and then to the default shown in the comment.

After changing this file, restart the notebook kernel (Kernel -> Restart) so it is read again.
"""

# AWS CLI profile to use (a name from ~/.aws/config or ~/.aws/credentials), for example "sandbox".
# Overrides the AWS_PROFILE and AWS_DEFAULT_PROFILE environment variables (both are set to this
# value). When a profile is set here, access keys found in the environment (AWS_ACCESS_KEY_ID ...)
# are ignored, so the profile really is the one in use.
AWS_PROFILE = None

# Region for everything. Overrides AWS_REGION / AWS_DEFAULT_REGION.
# Default: the profile's region, else "us-east-1".
AWS_REGION = None

# Second Region for cross-Region exercises (replication, disaster recovery, StackSets).
# Overrides CLOUDOPS_DR_REGION. Default: "us-west-2" (or "us-east-1" if AWS_REGION is us-west-2).
DR_REGION = None

# Name of the practice S3 bucket. Overrides CLOUDOPS_BUCKET.
# Default: "cloudops-soa-<account>-<region>".
BUCKET = None

# Instance type of the web servers. Overrides CLOUDOPS_INSTANCE_TYPE. Default: "t3.micro".
INSTANCE_TYPE = None

# True runs the cells marked with a lock (costly, or needing a manual prerequisite).
# Overrides RUN_EXPENSIVE. Default: False.
RUN_EXPENSIVE = None
