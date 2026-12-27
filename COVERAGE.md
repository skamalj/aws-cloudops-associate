# Coverage map: every SOA-C03 skill → notebook

Source: [AWS Certified CloudOps Engineer - Associate (SOA-C03) exam guide](https://docs.aws.amazon.com/aws-certification/latest/sysops-administrator-associate-03/sysops-administrator-associate-03.html):
5 domains, 14 tasks, 53 skills.

- Every skill has its own `##` section whose heading starts with the skill ID (search a notebook for `2.2.1`).
  This was checked by script: all 53 IDs are present, each in exactly one notebook.
- Every skill section starts with a table, **"What the skill asks → where it is covered"**, that maps each
  part of the skill's wording to a sub-section.
- Each topic has a **core notebook** (the 4-week plan) and an optional **deep dive** in `deep_dives/`. The
  tables below describe the two together; the table at the top of each skill section in the core notebook
  says which parts are in the core and which are in the deep dive. All 53 skills have a section in both.
- ✅ hands-on on AWS · 🔒 real code, off by default (cost, or needs an organization, a second account, a
  domain or a paid support plan) · 📝 notes only.

## Domain 1: Monitoring, Logging, Analysis, Remediation, and Performance Optimization (22%)

| Skill | Topic | Notebook | Hands-on | Off by default or notes |
|---|---|---|---|---|
| 1.1.1 | Monitoring and logging with CloudWatch, CloudTrail, Managed Prometheus (serverless, compute, AI) | 1.1a | ✅ metrics, custom metrics, anomaly detection, Logs, metric and subscription filters, Logs Insights, CloudTrail trail and data events, Prometheus workspace with remote write and PromQL, Lambda and Bedrock metrics | 🔒 CloudTrail Insights, Bedrock invocation logging, Prometheus scraper (needs EKS) · 📝 CloudTrail Lake |
| 1.1.2 | CloudWatch agent on EC2, ECS, EKS | 1.1a | ✅ agent installed and configured through Systems Manager, memory/disk/process metrics, app log, fleet roll-out, broken config fixed, ECS Container Insights | 🔒 EKS add-on (needs a cluster) |
| 1.1.3 | Alarms, composite alarms, invokable actions, troubleshooting | 1.1b | ✅ M-of-N alarms, the four missing-data treatments, direct actions (SNS, Lambda, EC2, Auto Scaling, OpsItem), actions through EventBridge, composite alarm with suppression, two stuck-alarm fixes | |
| 1.1.4 | Dashboards across accounts and Regions | 1.1b | ✅ dashboard from code, variables, cross-Region widget, Observability Access Manager sink, CloudFormation dashboard | 🔒 cross-account link (second account) · 📝 sharing (console only) |
| 1.1.5 | Notifications with Amazon SNS | 1.1b | ✅ topic, filter policies, topic policy, S3 / EventBridge / Auto Scaling publishing, two delivery failures diagnosed and fixed | |
| 1.2.1 | Analyse metrics and automate remediation (CloudWatch, Lambda, Systems Manager, CloudTrail, Kiro, DevOps Agent) | 1.2a | ✅ three end-to-end remediations (stopped process, full disk, unwanted security group change), DevOps Agent read call and event rule | 🔒 create an Agent Space · 📝 Kiro |
| 1.2.2 | EventBridge: route, enrich, deliver, troubleshoot | 1.2a | ✅ **route** (buses, rules, pattern operators, schedules, cross-Region), **enrich** (input transformer, Pipes with filter and enrichment), **deliver** (targets, retry, dead-letter queue, API destination, archive and replay), **troubleshoot** (rule that does not match, target without permission) | 🔒 cross-account bus |
| 1.2.3 | Systems Manager Automation runbooks | 1.2b | ✅ predefined runbooks, a custom runbook built step by step, started from SDK / EventBridge / alarm, approval, rate control, failed execution diagnosed | |
| 1.3.1 | Optimize compute with metrics, tags and tools | 1.3a | ✅ rightsizing from agent metrics and CPU credits, Compute Optimizer, Resource Groups and tag-based fleet actions, resize an instance, Lambda memory tuning, ECS sizing with two break-and-fix cases | 🔒 Cost Explorer rightsizing, Trusted Advisor · 📝 tag policies |
| 1.3.2 | EBS performance and volume types | 1.3b | ✅ benchmark, metrics, gp2 → gp3 with Elastic Volumes, file system growth, snapshot-restore initialization, cost finder | 🔒 fast snapshot restore |
| 1.3.3 | S3 performance (DataSync, Transfer Acceleration, multipart, Lifecycle) | 1.3b | ✅ multipart both ways, byte-range GETs, Transfer Acceleration, DataSync task, lifecycle rules including one S3 rejects, storage classes | 📝 Batch Operations pointer |
| 1.3.4 | Shared storage (EFS, FSx, S3 Files) | 1.3c | ✅ EFS with mount break-and-fix, throughput modes, lifecycle policies, access point; decision table | 🔒 FSx for OpenZFS, S3 Files · 📝 other FSx types |
| 1.3.5 | RDS performance (Performance Insights, alarms, RDS Proxy) | 1.3c | ✅ real load with pgbench, alarms, Enhanced Monitoring, Performance Insights / Database Insights, parameter group fix, storage autoscaling, RDS Proxy under a connection storm | 🔒 Database Insights Advanced, read replica |
| 1.3.6 | EC2 instances, storage and networking (placement groups) | 1.3d | ✅ placement groups (all three), ENA checks and allowance metrics, status checks and recovery alarms, IMDSv2, launch template versions | 🔒 Capacity Reservation · 📝 real cluster launch |

## Domain 2: Reliability and Business Continuity (22%)

| Skill | Topic | Notebook | Hands-on | Off by default or notes |
|---|---|---|---|---|
| 2.1.1 | Scaling in compute environments | 2.1a | ✅ target tracking under real load, step, simple, scheduled, predictive (forecast only), lifecycle hook, instance refresh, warm pool, failed-launch diagnosis, Lambda provisioned concurrency and ECS service scaling | 📝 mixed instances and Spot |
| 2.1.2 | Caching (CloudFront, ElastiCache) | 2.1b | ✅ CloudFront in front of the load balancer with hit/miss measurement, ElastiCache for Valkey with lazy loading, write-through, TTL and eviction | 📝 Memcached, serverless cache, DAX, API Gateway caching |
| 2.1.3 | Scaling managed databases (RDS, DynamoDB) | 2.1b | ✅ storage autoscaling, read replica and promotion, Aurora Serverless scaling under load, DynamoDB throttling, auto scaling, on-demand | 🔒 cross-Region replica, real instance resize · 📝 global tables |
| 2.2.1 | ELB and Route 53 health checks | 2.2a | ✅ listener rules, health check states and reason codes, target group attributes, access logs, 502 / 503 / 504 produced and fixed, Route 53 endpoint, string, alarm and calculated checks, failover records | 🔒 private endpoint health check · 📝 NLB, GWLB |
| 2.2.2 | Fault-tolerant systems (Multi-AZ) | 2.2b | ✅ RDS Multi-AZ failover timed, instance and AZ loss in the Auto Scaling group, zonal shift, EC2 recovery, SQS with dead-letter queue | 📝 Multi-AZ DB cluster, zonal autoshift |
| 2.3.1 | Automated snapshots and backups (AWS Backup) | 2.3a | ✅ backup plan by tag, on-demand backup of EC2, EBS, RDS, DynamoDB and S3, cross-Region copy, restore jobs, restore testing, Vault Lock, DLM, native backups | 🔒 cross-account copy |
| 2.3.2 | Restore databases for RTO, RPO, cost | 2.3a | ✅ RDS point-in-time restore after a "bad delete", backup replication, DynamoDB restores, method comparison table | 🔒 snapshot restore, replica promotion · 📝 Aurora backtrack and cloning |
| 2.3.3 | Versioning (S3, FSx) | 2.3b | ✅ S3 versioning, delete markers, restore, Object Lock, cross-Region replication | 🔒 FSx for OpenZFS snapshots · 📝 MFA delete, other FSx types |
| 2.3.4 | Disaster recovery procedures | 2.3b | ✅ pilot light in the second Region and a failover drill with measured RTO | 🔒 database restore in the DR Region · 📝 warm standby, active/active, Elastic Disaster Recovery |

## Domain 3: Deployment, Provisioning, and Automation (22%)

| Skill | Topic | Notebook | Hands-on | Off by default or notes |
|---|---|---|---|---|
| 3.1.1 | AMIs and container images (Image Builder) | 3.1a | ✅ AMI lifecycle and cross-Region copy, Image Builder pipeline with a real build, ECR with a CodeBuild image build, scanning, lifecycle, replication | 🔒 share an AMI (second account) |
| 3.1.2 | CloudFormation and CDK | 3.1b | ✅ template anatomy, change sets, stack policy, drift, rollback trigger, dynamic references, nested and cross-stack, helper scripts, CDK synth deployed through CloudFormation | 🔒 `cdk bootstrap` / `cdk deploy` |
| 3.1.3 | Deployment issues (subnet sizing, CloudFormation errors, permissions) | 3.1c | ✅ seven break-and-fix cases: failed create, name conflict, missing capability, service role, `UPDATE_ROLLBACK_FAILED`, `DELETE_FAILED`, a full /28 subnet | 📝 quota increase |
| 3.1.4 | Multi-Region and multi-account (RAM, StackSets) | 3.1d | ✅ self-managed StackSet to two Regions, overrides, drift, a failed instance fixed, RAM resource share | 🔒 service-managed StackSet, sharing with a principal |
| 3.1.5 | Deployment strategies and services | 3.1e | ✅ instance refresh with checkpoints and rollback, Lambda alias canary, CodeDeploy in-place with automatic rollback | 📝 ECS, Route 53 weighted, Elastic Beanstalk policies |
| 3.1.6 | Third-party tools (Terraform, Git) | 3.1f | ✅ Terraform state bucket and configuration (runs if `terraform` is installed), Git workflow on CodeCommit, CodePipeline deploying CloudFormation | 🔒 GitHub connection, CloudFormation Git sync |
| 3.2.1 | Automate operations (Systems Manager) | 3.2a | ✅ managed node break-and-fix, Run Command, State Manager, Patch Manager scan and install, maintenance window, Session Manager, Parameter Store, Inventory | 📝 Explorer, Quick Setup, Change Manager |
| 3.2.2 | Event-driven automation (Lambda, S3 events, EventBridge, DevOps Agent) | 3.2b | ✅ Lambda invocation models and failure handling, S3 notifications to Lambda / SQS / SNS / EventBridge, tag enforcement, Scheduler, Step Functions, DevOps Agent rule | 🔒 Agent Space and investigation |

## Domain 4: Security and Compliance (16%)

| Skill | Topic | Notebook | Hands-on | Off by default or notes |
|---|---|---|---|---|
| 4.1.1 | IAM features | 4.1a | ✅ MFA-protected role with a virtual device, roles and sessions, OIDC provider, resource policies, permissions boundaries, conditions and ABAC, evaluation logic by experiment | 🔒 password policy change · 📝 SAML, Cognito, passkeys |
| 4.1.2 | Troubleshoot and audit access | 4.1b | ✅ six real denials diagnosed, encoded message decoded, CloudTrail lookup, policy simulator, Access Analyzer findings and policy validation, credential report | 🔒 custom policy checks, unused access analyzer |
| 4.1.3 | Multi-account strategy (Organizations, SCPs, Identity Center) | 4.1c | ✅ read the organization, SCPs validated and simulated as a hierarchy, one enforced through a boundary | 🔒 create OUs, attach SCPs, permission sets · 📝 Control Tower |
| 4.1.4 | Remediate Trusted Advisor security checks | 4.1c | ✅ findings created and detected with plan-independent APIs, manual and automatic remediation | 🔒 reading real check results (paid support plan) |
| 4.1.5 | Compliance and continuous monitoring (Config, Regions) | 4.1d | ✅ Region restrictions validated and enforced; Config rules, Guard and Lambda rules, remediation, conformance pack, aggregator (when a recorder is running) | 🔒 creating a Config recorder, enabling a Region · 📝 Audit Manager, Artifact |
| 4.2.1 | Data classification | 4.2a | ✅ tag scheme, enforcement at creation and at access (ABAC), Block Public Access, access point, Object Lock | 🔒 Macie · 📝 tag policies |
| 4.2.2 | Encryption at rest (KMS) | 4.2b | ✅ key policies, grants, rotation, data keys, multi-Region key, S3 / EBS / EFS encryption, four break-and-fix cases | 🔒 RDS encryption by snapshot copy, EBS encryption by default |
| 4.2.3 | Encryption in transit (ACM) | 4.2c | ✅ imported certificate on an HTTPS listener, security policies, SNI, enforce TLS on S3 and RDS, four break-and-fix cases | 🔒 public certificate (needs a domain) |
| 4.2.4 | Store secrets | 4.2c | ✅ Secrets Manager versions, rotation Lambda, replication, Parameter Store SecureString, use from EC2 and CloudFormation | 📝 advanced parameters |
| 4.2.5 | Findings and remediation (Security Hub, GuardDuty, Config, Inspector, Security Agent) | 4.2d | ✅ sample findings, routing through EventBridge, automatic isolation, reports (when the services are on) | 🔒 enabling GuardDuty, Security Hub, Inspector · 📝 Security Agent |

## Domain 5: Networking and Content Delivery (18%)

| Skill | Topic | Notebook | Hands-on | Off by default or notes |
|---|---|---|---|---|
| 5.1.1 | Configure a VPC | 5.1a | ✅ a VPC built step by step: subnets, route tables, internet gateway, NAT gateway, IPv6 and egress-only gateway, security groups vs network ACLs | 🔒 regional NAT gateway |
| 5.1.2 | Private connectivity (endpoints, PrivateLink, peering) | 5.1a | ✅ gateway and interface endpoints, an endpoint service consumed from another VPC, peering with routing and DNS | 📝 transit gateway pointer |
| 5.1.3 | Audit network protection services | 5.1b | ✅ a WAF web ACL and DNS Firewall rule to audit, then a read-only audit of WAF, DNS Firewall, Shield, Network Firewall | 🔒 Network Firewall creation · 📝 Firewall Manager |
| 5.1.4 | Network cost optimization | 5.1b | ✅ idle Elastic IPs, public IPv4 use, NAT vs gateway endpoint measured, price lookup | 🔒 Cost Explorer query |
| 5.2.1 | Configure DNS (Route 53 Resolver) | 5.2a | ✅ private hosted zone, split-horizon, inbound and outbound Resolver endpoints with a forwarding rule | 📝 RAM sharing, DNSSEC |
| 5.2.2 | Routing policies and query logging | 5.2a | ✅ every routing policy with real records, public and Resolver query logging | 📝 traffic flow policies |
| 5.2.3 | Content and service distribution (CloudFront, Global Accelerator) | 5.2b | ✅ a distribution with S3 and load balancer origins, policies, function, signed URL; Global Accelerator in front of the load balancer | 🔒 alternate domain name |
| 5.3.1 | Troubleshoot VPC configurations | 5.3a | ✅ eight break-and-fix scenarios with Reachability Analyzer, including transit gateway routing | 📝 Network Access Analyzer |
| 5.3.2 | Networking logs | 5.3a | ✅ VPC flow logs, ELB access logs, WAF logs, CloudFront logs, container logs, each read and interpreted | 📝 CloudFront real-time logs |
| 5.3.3 | CloudFront caching issues | 5.3b | ✅ seven problems diagnosed with `X-Cache`, `Age`, metrics and logs | |
| 5.3.4 | Hybrid and private connectivity issues | 5.3b | ✅ Site-to-Site VPN with tunnels down as the object of study, four private connectivity faults | 📝 Direct Connect, Client VPN |
| 5.3.5 | CloudWatch network monitoring | 5.3b | ✅ Network Synthetic Monitor, Internet Monitor, Network Flow Monitor | 🔒 Performance Monitor |

## Where the AWS learning plan's labs are covered

The [AWS CloudOps Engineer Learning Plan](https://skillbuilder.aws/learning-plan/BZJS8KQ916/aws-cloudops-engineer-learning-plan-includes-labs/8ZFKBMAMFH) has 20 labs. The notebooks cover the same ground:

| Learning plan lab | Notebook |
|---|---|
| Configuring IAM identity and resource-based policies | 4.1a |
| CloudWatch anomaly detection | 1.1a |
| Collecting and analyzing logs with CloudWatch Logs Insights | 1.1a |
| Monitoring applications and infrastructure | 1.1a, 1.1b |
| Configuring and deploying a VPC for a 3-tier web app | 00, 5.1a |
| Comparing VPC peering and Transit Gateway | 5.1a, 5.3a |
| VPC logging and troubleshooting | 5.3a |
| Troubleshooting network connectivity in a peered VPC | 5.3a, 5.3b |
| Rightsize EC2 instances using CloudWatch metrics | 1.3a |
| Optimize container workloads on Amazon ECS | 1.3a |
| Managing EBS volumes | 1.3b |
| Multipart uploads, Batch Operations, cross-Region replication with S3 | 1.3b, 2.3b |
| Aurora Serverless v2 scalability | 2.1b |
| Configuring high availability for your application | 2.2a, 2.2b |
| CloudFront for dynamic content acceleration | 5.2b |
| Deploying and managing infrastructure as code | 3.1b |
| Creating and automating backups with AWS Backup | 2.3a |
| Automate infrastructure compliance with AWS Config | 4.1d |
| Automate patch operations with Patch Manager | 3.2a |
| Automating operations as code | 1.2b |
