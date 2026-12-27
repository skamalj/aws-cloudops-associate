# AWS Certified CloudOps Engineer - Associate (SOA-C03) practice notebooks

Hands-on Jupyter notebooks, sized for **4 weeks at about 7 hours a week**, that follow the
[SOA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/sysops-administrator-associate-03/sysops-administrator-associate-03.html)
skill by skill, built around one continuous story. Every skill is practised on real AWS services.

> **Status:** the notebooks were written from the current AWS documentation and statically checked
> (Python syntax, boto3 method and parameter names, CloudFormation templates). They have **not been
> executed against a real AWS account**. Expect to fix the odd cell; each notebook's hardest spots are
> listed under [Cells most likely to need a fix](#cells-most-likely-to-need-a-fix).

## The story: operating the SafeDrive claims portal

You are the CloudOps engineer at SafeDrive Insurance. You operate the **claims portal**: a small web
application on Amazon EC2 behind an Application Load Balancer and an Auto Scaling group, with an Amazon
RDS for PostgreSQL database, in one VPC. Each notebook is a chapter of running that system: monitor it,
break it and fix it, scale it, back it up, automate it, secure it, and troubleshoot its network.

The application (`common/app/app.py`) has endpoints made for practice:

| Endpoint | Does | Used for |
|---|---|---|
| `/` | shows which instance and Availability Zone answered | load balancing, failover, caching |
| `/health` | returns 200 | health checks |
| `/work?ms=N` | burns CPU | scaling and CPU alarms |
| `/slow?ms=N` | waits | latency metrics, timeouts (504) |
| `/error` | returns 500 | error-rate alarms |

It writes one JSON line per request to an access log, which the notebooks ship to CloudWatch Logs.

## Exam at a glance

| Domain | Weight | Folder |
|---|---|---|
| 1. Monitoring, Logging, Analysis, Remediation, and Performance Optimization | 22% | `domain1_monitoring_performance/` |
| 2. Reliability and Business Continuity | 22% | `domain2_reliability_continuity/` |
| 3. Deployment, Provisioning, and Automation | 22% | `domain3_deployment_automation/` |
| 4. Security and Compliance | 16% | `domain4_security_compliance/` |
| 5. Networking and Content Delivery | 18% | `domain5_networking_delivery/` |

5 domains, 14 tasks, 53 skills. **[COVERAGE.md](COVERAGE.md)** maps every skill to its notebook and says
what is hands-on, what is off by default and what is notes only. It also maps the 20 labs of the
[AWS CloudOps Engineer Learning Plan](https://skillbuilder.aws/learning-plan/BZJS8KQ916/aws-cloudops-engineer-learning-plan-includes-labs/8ZFKBMAMFH)
to notebooks.

## Core notebooks (36, plus setup and teardown)

| # | Notebook | Skills | What you do | Core time |
|---|---|---|---|---|
| 00 | `00_setup/00_environment_setup` | - | Bucket, base network, first web server. **Run first.** | 20 min |
| 1.1a | `1.1a_monitoring_logging` | 1.1.1, 1.1.2 | Metrics, logs, CloudTrail, Managed Prometheus, the CloudWatch agent | 55 min |
| 1.1b | `1.1b_alarms_dashboards_notifications` | 1.1.3 - 1.1.5 | Alarms and composite alarms, dashboards, SNS | 55 min |
| 1.2a | `1.2a_remediation_eventbridge` | 1.2.1, 1.2.2 | Three automatic remediations; EventBridge route, enrich, deliver, troubleshoot | 1 h 00 |
| 1.2b | `1.2b_automation_runbooks` | 1.2.3 | Systems Manager Automation runbooks | 32 min |
| 1.3a | `1.3a_compute_performance` | 1.3.1 | Rightsizing, Compute Optimizer, tags, Lambda and ECS tuning | 50 min |
| 1.3b | `1.3b_storage_performance` | 1.3.2, 1.3.3 | EBS volume types and metrics, S3 transfer and lifecycle | 45 min |
| 1.3c | `1.3c_shared_storage_database_performance` | 1.3.4, 1.3.5 | EFS, FSx, S3 Files; RDS metrics, Database Insights, RDS Proxy | 55 min |
| 1.3d | `1.3d_ec2_capabilities` | 1.3.6 | Placement groups, enhanced networking, status checks | 25 min |
| 2.1a | `2.1a_scaling_compute` | 2.1.1 | EC2 Auto Scaling in depth, Lambda and ECS scaling | 1 h 00 |
| 2.1b | `2.1b_caching_database_scaling` | 2.1.2, 2.1.3 | CloudFront and ElastiCache caching; RDS, Aurora, DynamoDB scaling | 1 h 05 |
| 2.2a | `2.2a_load_balancer_route53_health` | 2.2.1 | Load balancer and Route 53 health checks, 502 / 503 / 504 | 1 h 00 |
| 2.2b | `2.2b_fault_tolerance` | 2.2.2 | Multi-AZ failover, losing an instance and an AZ, zonal shift | 45 min |
| 2.3a | `2.3a_backup_restore` | 2.3.1, 2.3.2 | AWS Backup, point-in-time restore | 1 h 05 |
| 2.3b | `2.3b_versioning_dr` | 2.3.3, 2.3.4 | S3 versioning and replication, a pilot-light DR drill | 45 min |
| 3.1a | `3.1a_images` | 3.1.1 | AMIs, EC2 Image Builder, Amazon ECR | 40 min |
| 3.1b | `3.1b_cloudformation_cdk` | 3.1.2 | CloudFormation in depth, AWS CDK | 1 h 00 |
| 3.1c | `3.1c_deployment_issues` | 3.1.3 | Seven failed deployments to diagnose and fix | 45 min |
| 3.1d | `3.1d_stacksets_ram` | 3.1.4 | StackSets across Regions, AWS RAM | 30 min |
| 3.1e | `3.1e_deployment_strategies` | 3.1.5 | Instance refresh, Lambda canary, CodeDeploy with rollback | 40 min |
| 3.1f | `3.1f_terraform_git` | 3.1.6 | Terraform state and workflow, Git-driven pipeline | 30 min |
| 3.2a | `3.2a_systems_manager` | 3.2.1 | Run Command, State Manager, Patch Manager, Session Manager | 55 min |
| 3.2b | `3.2b_event_driven_automation` | 3.2.2 | Lambda, S3 event notifications, Scheduler, Step Functions | 40 min |
| 4.1a | `4.1a_iam_features` | 4.1.1 | MFA, roles, federation, resource policies, conditions | 45 min |
| 4.1b | `4.1b_troubleshoot_access` | 4.1.2 | Access denied: CloudTrail, policy simulator, Access Analyzer | 30 min |
| 4.1c | `4.1c_multi_account_trusted_advisor` | 4.1.3, 4.1.4 | Organizations and SCPs, Trusted Advisor remediation | 30 min |
| 4.1d | `4.1d_continuous_compliance` | 4.1.5 | AWS Config rules, remediation, conformance packs, Region controls | 30 min |
| 4.2a | `4.2a_data_classification` | 4.2.1 | Classification tags, ABAC, Macie | 20 min |
| 4.2b | `4.2b_encryption_at_rest_kms` | 4.2.2 | AWS KMS in depth, encrypting S3, EBS, EFS | 40 min |
| 4.2c | `4.2c_encryption_in_transit_secrets` | 4.2.3, 4.2.4 | ACM and TLS, Secrets Manager, Parameter Store | 38 min |
| 4.2d | `4.2d_security_findings_remediation` | 4.2.5 | GuardDuty, Security Hub, Inspector, Config findings | 23 min |
| 5.1a | `5.1a_vpc_connectivity` | 5.1.1, 5.1.2 | Build a VPC; endpoints, PrivateLink, peering | 1 h 00 |
| 5.1b | `5.1b_network_protection_cost` | 5.1.3, 5.1.4 | Audit WAF, DNS Firewall, Shield, Network Firewall; network cost | 35 min |
| 5.2a | `5.2a_dns_route53_resolver` | 5.2.1, 5.2.2 | Private zones, Resolver endpoints, every routing policy | 45 min |
| 5.2b | `5.2b_cloudfront_global_accelerator` | 5.2.3 | CloudFront distribution, Global Accelerator | 35 min |
| 5.3a | `5.3a_vpc_troubleshooting_logs` | 5.3.1, 5.3.2 | Eight network faults to fix; flow, ELB, WAF, CloudFront, container logs | 1 h 03 |
| 5.3b | `5.3b_cdn_hybrid_network_monitoring` | 5.3.3 - 5.3.5 | CloudFront caching problems, VPN, CloudWatch network monitoring | 48 min |
| 99 | `99_cleanup/99_teardown` | - | Deletes everything. **Run last.** | 10 min |

## The 4-week plan (about 7 hours a week)

The **core notebooks** are sized to finish the whole exam guide in 4 weeks at about 7 hours a week.
Each core notebook states its time in the header (⏱), including waiting time.

| Week | Notebooks | Focus | Time |
|---|---|---|---|
| 1 | 00, 1.1a, 1.1b, 1.2a, 1.2b, 1.3a, 1.3b, 1.3c, 1.3d | Setup, then Domain 1: monitoring, remediation, performance | 6 h 37 |
| 2 | 2.1a, 2.1b, 2.2a, 2.2b, 2.3a, 2.3b, 3.1a | Domain 2: scaling, high availability, backup and DR; images | 6 h 20 |
| 3 | 3.1b, 3.1c, 3.1d, 3.1e, 3.1f, 3.2a, 3.2b, 4.1a, 4.1b, 4.1c, 4.1d | Rest of Domain 3: infrastructure as code, deployment, automation; IAM and compliance | 7 h 15 |
| 4 | 4.2a, 4.2b, 4.2c, 4.2d, 5.1a, 5.1b, 5.2a, 5.2b, 5.3a, 5.3b, 99 | Data protection; Domain 5: networking; teardown | 6 h 57 |
| | | **Total** | **27 h 09** |

- That leaves about 51 minutes of the 28 hours for re-doing quizzes and for cells that need a second run.
- The times are estimates from the content and the waits of each notebook. **Nobody has timed a real
  run**, so treat the first notebooks as a calibration and adjust.
- Several notebooks start a slow resource early (a database restore, a CloudFront distribution, a
  Multi-AZ conversion) and use it later. Keep going while it builds; do not wait for it.
- Use a spare 5 minutes for the quiz at the end of each notebook.

### Core notebooks and deep dives

Every topic exists twice:

| | Core notebook | Deep dive |
|---|---|---|
| Where | `domainN_.../<name>.ipynb` | `domainN_.../deep_dives/<name>_deepdive.ipynb` |
| Purpose | Covers every skill of the exam guide with one representative exercise per part of the skill | The other variants, more break-and-fix cases, slow or costly exercises, most 🔒 cells |
| When | The 4-week plan | Optional: after the 4 weeks, or for a domain where your practice-exam score is weak |
| Size | about 2,200 cells in 36 notebooks | about 4,400 cells in 36 notebooks |

Each skill section in a core notebook starts with a table showing what is covered **here** and what is
in the **deep dive**, and ends with a `➡️ Deep dive:` line. Deep dives run on their own, but several
reuse the core's resource names: **run the core notebook's Cleanup before starting its deep dive**
(each deep dive's header says when this matters).

## How each notebook is organised

1. **Header** - the story chapter, the task statement, the skills covered and the time it takes (⏱).
2. **Key points for the exam** - a few bullets and "choose X when ..." tables.
3. **Setup and catch-up cell** - builds any shared infrastructure that is missing.
4. **One section per skill**, in exam-guide order, with the skill ID in the heading. Each section starts
   with a table, **"What the skill asks → where it is covered"** (core and deep dive), so every word of the
   skill is accounted for.
   Code cells are small and do one thing each.
   - Troubleshooting skills are **break and fix**: a resource is misconfigured on purpose, you see the
     symptom, diagnose it with the AWS tool the exam expects, fix it and confirm.
   - 🖥️ **Console check** - where to look in the AWS console after an action, and what to notice.
   - 📘 **Concept** - a fuller explanation of an idea that scenario questions depend on.
   - 🔒 - real code that is off by default. Set `U.RUN_EXPENSIVE = True` (or the named flag) to run it.
5. **Exam traps** and a **quiz** (answers collapsed).
6. **Cleanup**, starting with a table of what is kept for later notebooks.

## Getting started

**Prerequisites**

- An AWS **sandbox account** and credentials with administrator-like rights (`aws sts get-caller-identity`
  works). The notebooks create IAM roles, VPCs, databases and security settings.
- [uv](https://docs.astral.sh/uv/) and Python 3.10+.
- Optional, for a few sections: Node.js (CDK synth in 3.1b), the `terraform` binary (3.1f), the AWS CLI
  with the Session Manager plugin (interactive sessions in 3.2a). Those cells check first and skip if missing.

**Steps**

Install uv once if you do not have it:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```bash
git clone https://github.com/skamalj/aws-cloudops-associate.git && cd aws-cloudops-associate
```

```bash
uv sync
```

Set your AWS profile and Region in `common/settings.py` (see Configuration below).

```bash
uv run jupyter lab
```

Run `00_setup/00_environment_setup.ipynb`, then continue with 1.1a.

**Order.** The notebooks follow the exam guide, and going in order is best. You can also open any
notebook directly: its catch-up cell (`C.ensure_...`) builds what is missing. The first build of the
database takes about 10 minutes.

**Configuration: edit `common/settings.py`**

All settings are in one file, [`common/settings.py`](common/settings.py). Every notebook imports the
shared helpers first, and they read this file. A value set there **overrides** the environment variable.

| Setting in `settings.py` | Environment variable it overrides | Default | Meaning |
|---|---|---|---|
| `AWS_PROFILE` | `AWS_PROFILE`, `AWS_DEFAULT_PROFILE` | default credential chain | AWS CLI profile to use |
| `AWS_REGION` | `AWS_REGION`, `AWS_DEFAULT_REGION` | the profile's Region, else `us-east-1` | Region for everything |
| `DR_REGION` | `CLOUDOPS_DR_REGION` | `us-west-2` (or `us-east-1`) | Second Region for replication, DR and StackSets |
| `BUCKET` | `CLOUDOPS_BUCKET` | `cloudops-soa-<account>-<region>` | Practice bucket |
| `INSTANCE_TYPE` | `CLOUDOPS_INSTANCE_TYPE` | `t3.micro` | Instance type of the web servers |
| `RUN_EXPENSIVE` | `RUN_EXPENSIVE` | `False` | `True` runs 🔒 cells |

- When `AWS_PROFILE` is set in the file, access keys in the environment (`AWS_ACCESS_KEY_ID` ...) are
  ignored inside the notebooks, so the profile is the one really in use.
- The profile and Region also apply to shell commands the notebooks start (`!aws ...`, Terraform, CDK).
- Restart the kernel after editing the file. The first cell of each notebook prints the profile, Region
  and bucket in use; `U.whoami()` also shows the account and identity.

## Shared infrastructure

Built on demand by `common/catchup.py` and kept between notebooks:

| Resource | Built by | Used by | Idle cost |
|---|---|---|---|
| Bucket `cloudops-soa-<account>-<region>` (state file, logs) | `C.ensure_bucket()` | all | storage |
| Stack `cloudops-base-network` (VPC, 4 subnets, 3 security groups, no NAT) | `C.ensure_network()` | all | none |
| Instance profile `cloudops-ec2-role` | `C.ensure_instance_profile()` | all | none |
| Instance `cloudops-web-1` | `C.ensure_web_instance()` | most | one `t3.micro` |
| Load balancer `cloudops-alb` + Auto Scaling group `cloudops-web-asg` | `C.ensure_web_tier()` | 1.1, 2.x, 3.1e, 4.2c, 5.x | a load balancer and two `t3.micro` |
| Database `cloudops-db` (PostgreSQL, `db.t4g.micro`) | `C.ensure_database()` | 1.3c, 2.1b, 2.2b, 2.3, 4.2 | one `db.t4g.micro` |
| SNS topic `cloudops-alerts`, role `cloudops-lambda-role` | `C.ensure_alert_topic()`, `C.ensure_lambda_role()` | many | none |

Every notebook's Cleanup section starts with **"Before you delete: what later notebooks use"**. Notebooks
that break a shared resource on purpose restore it before they end.

## Cost and safety

- **This is not free.** While you practise, the shared web tier and database cost roughly a few US
  dollars a day. Notebooks that create hourly-billed resources (NAT gateway, transit gateway, VPN,
  Global Accelerator, ElastiCache, Aurora, interface endpoints, Resolver endpoints) mark them 💰 and
  delete them in their own cleanup. **Run each notebook's Cleanup section.**
- **Pausing for more than a day?** Run `99_cleanup/99_teardown.ipynb`. It previews everything first and
  deletes only when you set `CONFIRM = True`. Run it twice.
- **Account-wide settings are guarded.** Changing the IAM password policy, starting an AWS Config
  recorder, enabling GuardDuty, Security Hub, Inspector or Macie, opting in to Compute Optimizer and
  anything that changes an AWS Organization are off by default behind named flags. The notebooks read
  the current state first and restore it in cleanup.
- **Never done:** subscribing to Shield Advanced, registering a domain, buying Reserved Instances or
  Savings Plans.
- Everything is named `cloudops-*` and tagged `project=soa-c03-practice`.

## Cells most likely to need a fix

Nothing was run against AWS, so check these first if something fails:

| Area | Notebooks | Why |
|---|---|---|
| Services new to this exam version: AWS DevOps Agent (now named AWS Ops Agent), Security Agent, S3 Files | 1.2a, 3.2b, 4.2d, 1.3c | New APIs; mostly read-only calls and 🔒 cells |
| Timing-dependent steps (metrics, logs, CloudTrail events, scaling activity, DNS failover) | most | Cells wait with fixed delays; the text says where to simply run the cell again |
| Break-and-fix that depends on an exact failure mode | 3.1c, 2.1a, 2.2a, 5.3a | The symptom may look slightly different from the description |
| Package installs on the web server (`pgbench`, `psql`, CodeDeploy agent, `amazon-efs-utils`) | 1.3c, 2.3a, 3.1e, 4.2c | Package names on Amazon Linux 2023 were not tested |
| CloudWatch network monitoring, Reachability Analyzer explanation codes, VPN options | 5.3a, 5.3b | Output field and metric names taken from the docs |
| Short-lived certificates and zones under `example.com` | 4.2c, 5.2a | ACM or Route 53 may refuse the name; flags let you skip |
| GuardDuty, Security Hub, Inspector hands-on | 4.2d | Needs the enable flags set, otherwise the cells skip |
| Quotas (5 VPCs per Region, Elastic IPs, instances) | 5.1a, 5.3a, 2.3b | A busy account may hit a default quota |

`python tools/nbcheck.py <notebook>` re-validates every boto3 call against your installed boto3 version.

## Repository layout

```
00_setup/                         setup notebook (run first)
domain1_monitoring_performance/   8 core notebooks + deep_dives/
domain2_reliability_continuity/   6 core notebooks + deep_dives/
domain3_deployment_automation/    8 core notebooks + deep_dives/
domain4_security_compliance/      8 core notebooks + deep_dives/
domain5_networking_delivery/      6 core notebooks + deep_dives/
99_cleanup/                       teardown notebook (run last)
common/
  settings.py           YOUR settings: AWS profile, Region ... (edit this)
  utils.py              helpers; applies settings.py (imported as U)
  catchup.py            ensure_* functions for the shared infrastructure (C)
  monitoring.py         catch-up helpers for the Domain 1 notebooks (M)
  netlab.py             the troubleshooting network lab for 5.3a / 5.3b (N)
  app/app.py            the claims portal
  templates/            CloudFormation templates for the base network and the lab
tools/
  nbcheck.py            static checker (syntax, cell size, boto3 parameters)
  build_nb.py           converts a jupytext .py file to .ipynb
COVERAGE.md             skill-by-skill coverage map
pyproject.toml, uv.lock dependencies (managed with uv)
```

Notebooks write generated files (Lambda code, templates, policies) to a `scripts/` folder next to them.
These are ignored by git and can contain throwaway private keys; delete them when you finish.
