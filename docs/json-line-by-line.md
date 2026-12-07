# JSON files: line-by-line explanations

JSON does not permit comments. These companion notes keep every policy and
dashboard importable without adding invalid `//` or `#` lines. Line numbers
refer to the JSON source files. `/` paths below are JSON pointers; `~1` means
a literal `/` inside a field name. Repeated closing lines simply finish the
object or list shown by that path. None of these notes changes permissions.

## infra/iam/github-trust-policy.json

AWS uses this trust policy to decide which GitHub OIDC identities may assume the CI role. The two subjects permit only this repository's develop and main branches. This is role trust, not the role's ECR/EKS permission policy.

| Source line | JSON field/path | Explanation |
| --- | --- | --- |
| 1 | `/` | Start an object containing named fields. |
| 2 | `/Version` | Select IAM policy language version 2012-10-17; this is not a release date for the application. |
| 3 | `/Statement` | Start the list of IAM permission/trust statements; AWS evaluates all applicable statements. Start an ordered list of values/objects. |
| 4 | `/Statement/0` | Start an object containing named fields. |
| 5 | `/Statement/0/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 6 | `/Statement/0/Principal` | Name who is trusted by this resource/trust policy; it is not an action permission list. Start an object containing named fields. |
| 7 | `/Statement/0/Principal/Federated` | Trust the named IAM OIDC provider as the issuer of web-identity tokens. |
| 8 | `/Statement/0/Principal` | Finish this object; its named fields are complete. |
| 9 | `/Statement/0/Action` | List the AWS API permissions or STS assumption action governed by this statement. Exchange a trusted OIDC token for temporary IAM role credentials. |
| 10 | `/Statement/0/Condition` | Further restrict when this statement applies. Start an object containing named fields. |
| 11 | `/Statement/0/Condition/StringEquals` | Require an exact string match for the following claim or condition values. Start an object containing named fields. |
| 12 | `/Statement/0/Condition/StringEquals/token.actions.githubusercontent.com:aud` | Match the web-identity token audience to AWS STS. |
| 13 | `/Statement/0/Condition/StringEquals/token.actions.githubusercontent.com:sub` | Require one of the exact GitHub branch subjects below. Start an ordered list of values/objects. |
| 14 | `/Statement/0/Condition/StringEquals/token.actions.githubusercontent.com:sub/0` | Trust only this immutable GitHub owner/repository identity on the exact branch named in the subject. |
| 15 | `/Statement/0/Condition/StringEquals/token.actions.githubusercontent.com:sub/1` | Trust only this immutable GitHub owner/repository identity on the exact branch named in the subject. |
| 16 | `/Statement/0/Condition/StringEquals/token.actions.githubusercontent.com:sub` | Finish this list. |
| 17 | `/Statement/0/Condition/StringEquals` | Finish this object; its named fields are complete. |
| 18 | `/Statement/0/Condition` | Finish this object; its named fields are complete. |
| 19 | `/Statement/0` | Finish this object; its named fields are complete. |
| 20 | `/Statement` | Finish this list. |
| 21 | `/` | Finish this object; its named fields are complete. |

## infra/iam/ecr-push-policy.json

The CI role uses this policy to log Docker into ECR and upload images only to the devops-demo repository. Registry token creation requires Resource "*"; the image operations are scoped to the repository ARN.

| Source line | JSON field/path | Explanation |
| --- | --- | --- |
| 1 | `/` | Start an object containing named fields. |
| 2 | `/Version` | Select IAM policy language version 2012-10-17; this is not a release date for the application. |
| 3 | `/Statement` | Start the list of IAM permission/trust statements; AWS evaluates all applicable statements. Start an ordered list of values/objects. |
| 4 | `/Statement/0` | Start an object containing named fields. |
| 5 | `/Statement/0/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 6 | `/Statement/0/Action` | List the AWS API permissions or STS assumption action governed by this statement. Obtain a temporary ECR registry sign-in token; this operation uses Resource "*". |
| 7 | `/Statement/0/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 8 | `/Statement/0` | Finish this object; its named fields are complete. |
| 9 | `/Statement/1` | Start an object containing named fields. |
| 10 | `/Statement/1/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 11 | `/Statement/1/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 12 | `/Statement/1/Action/0` | Check which Docker image layers already exist in ECR. |
| 13 | `/Statement/1/Action/1` | Begin uploading a new Docker image layer. |
| 14 | `/Statement/1/Action/2` | Send a chunk of a Docker image layer to ECR. |
| 15 | `/Statement/1/Action/3` | Finalize a completed layer upload. |
| 16 | `/Statement/1/Action/4` | Write the image manifest/tag after its layers have uploaded. |
| 17 | `/Statement/1/Action/5` | Read an image manifest from this repository. |
| 18 | `/Statement/1/Action` | Finish this list. |
| 19 | `/Statement/1/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 20 | `/Statement/1` | Finish this object; its named fields are complete. |
| 21 | `/Statement` | Finish this list. |
| 22 | `/` | Finish this object; its named fields are complete. |

## infra/iam/eks-access-policy.json

The CI role may describe this existing EKS cluster to configure kubectl. Actual workload changes also require the EKS access entry and namespace-scoped Kubernetes RBAC; DescribeCluster alone does not authorize deployments.

| Source line | JSON field/path | Explanation |
| --- | --- | --- |
| 1 | `/` | Start an object containing named fields. |
| 2 | `/Version` | Select IAM policy language version 2012-10-17; this is not a release date for the application. |
| 3 | `/Statement` | Start the list of IAM permission/trust statements; AWS evaluates all applicable statements. Start an ordered list of values/objects. |
| 4 | `/Statement/0` | Start an object containing named fields. |
| 5 | `/Statement/0/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 6 | `/Statement/0/Action` | List the AWS API permissions or STS assumption action governed by this statement. Read the existing cluster endpoint/certificate and metadata; this alone cannot change Kubernetes workloads. |
| 7 | `/Statement/0/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 8 | `/Statement/0` | Finish this object; its named fields are complete. |
| 9 | `/Statement` | Finish this list. |
| 10 | `/` | Finish this object; its named fields are complete. |

## infra/iam/load-balancer-controller-policy.json

This vendor-derived controller policy lets the AWS Load Balancer Controller discover networking and reconcile ALBs, listeners, target groups, tags and related security groups. Optional integrations are included by the vendor policy even if this demo does not use them. Conditions constrain operations by service, resource tags or request tags. The policy is broader than the application's PDF IAM roles and belongs to the controller identity.

| Source line | JSON field/path | Explanation |
| --- | --- | --- |
| 1 | `/` | Start an object containing named fields. |
| 2 | `/Version` | Select IAM policy language version 2012-10-17; this is not a release date for the application. |
| 3 | `/Statement` | Start the list of IAM permission/trust statements; AWS evaluates all applicable statements. Start an ordered list of values/objects. |
| 4 | `/Statement/0` | Start an object containing named fields. |
| 5 | `/Statement/0/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 6 | `/Statement/0/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 7 | `/Statement/0/Action/0` | Let AWS create its service-linked role for Elastic Load Balancing, constrained by the condition. |
| 8 | `/Statement/0/Action` | Finish this list. |
| 9 | `/Statement/0/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 10 | `/Statement/0/Condition` | Further restrict when this statement applies. Start an object containing named fields. |
| 11 | `/Statement/0/Condition/StringEquals` | Require an exact string match for the following claim or condition values. Start an object containing named fields. |
| 12 | `/Statement/0/Condition/StringEquals/iam:AWSServiceName` | Only create the service-linked role for the Elastic Load Balancing service. |
| 13 | `/Statement/0/Condition/StringEquals` | Finish this object; its named fields are complete. |
| 14 | `/Statement/0/Condition` | Finish this object; its named fields are complete. |
| 15 | `/Statement/0` | Finish this object; its named fields are complete. |
| 16 | `/Statement/1` | Start an object containing named fields. |
| 17 | `/Statement/1/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 18 | `/Statement/1/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 19 | `/Statement/1/Action/0` | Allow the controller to call ec2 Describe Account Attributes for load-balancer reconciliation; this demo may not use every optional integration. |
| 20 | `/Statement/1/Action/1` | Allow the controller to call ec2 Describe Addresses for load-balancer reconciliation; this demo may not use every optional integration. |
| 21 | `/Statement/1/Action/2` | Allow the controller to call ec2 Describe Availability Zones for load-balancer reconciliation; this demo may not use every optional integration. |
| 22 | `/Statement/1/Action/3` | Allow the controller to call ec2 Describe Internet Gateways for load-balancer reconciliation; this demo may not use every optional integration. |
| 23 | `/Statement/1/Action/4` | Allow the controller to call ec2 Describe Vpcs for load-balancer reconciliation; this demo may not use every optional integration. |
| 24 | `/Statement/1/Action/5` | Allow the controller to call ec2 Describe Vpc Peering Connections for load-balancer reconciliation; this demo may not use every optional integration. |
| 25 | `/Statement/1/Action/6` | Allow the controller to call ec2 Describe Subnets for load-balancer reconciliation; this demo may not use every optional integration. |
| 26 | `/Statement/1/Action/7` | Allow the controller to call ec2 Describe Security Groups for load-balancer reconciliation; this demo may not use every optional integration. |
| 27 | `/Statement/1/Action/8` | Allow the controller to call ec2 Describe Instances for load-balancer reconciliation; this demo may not use every optional integration. |
| 28 | `/Statement/1/Action/9` | Allow the controller to call ec2 Describe Network Interfaces for load-balancer reconciliation; this demo may not use every optional integration. |
| 29 | `/Statement/1/Action/10` | Allow the controller to call ec2 Describe Tags for load-balancer reconciliation; this demo may not use every optional integration. |
| 30 | `/Statement/1/Action/11` | Allow the controller to call ec2 Get Coip Pool Usage for load-balancer reconciliation; this demo may not use every optional integration. |
| 31 | `/Statement/1/Action/12` | Allow the controller to call ec2 Describe Coip Pools for load-balancer reconciliation; this demo may not use every optional integration. |
| 32 | `/Statement/1/Action/13` | Allow the controller to call ec2 Get Security Groups For Vpc for load-balancer reconciliation; this demo may not use every optional integration. |
| 33 | `/Statement/1/Action/14` | Allow the controller to call ec2 Validate Security Group Quotas For Interface for load-balancer reconciliation; this demo may not use every optional integration. |
| 34 | `/Statement/1/Action/15` | Allow the controller to call ec2 Describe Ipam Pools for load-balancer reconciliation; this demo may not use every optional integration. |
| 35 | `/Statement/1/Action/16` | Allow the controller to call ec2 Describe Route Tables for load-balancer reconciliation; this demo may not use every optional integration. |
| 36 | `/Statement/1/Action/17` | Allow the controller to call elasticloadbalancing Describe Load Balancers for load-balancer reconciliation; this demo may not use every optional integration. |
| 37 | `/Statement/1/Action/18` | Allow the controller to call elasticloadbalancing Describe Load Balancer Attributes for load-balancer reconciliation; this demo may not use every optional integration. |
| 38 | `/Statement/1/Action/19` | Allow the controller to call elasticloadbalancing Describe Listeners for load-balancer reconciliation; this demo may not use every optional integration. |
| 39 | `/Statement/1/Action/20` | Allow the controller to call elasticloadbalancing Describe Listener Certificates for load-balancer reconciliation; this demo may not use every optional integration. |
| 40 | `/Statement/1/Action/21` | Allow the controller to call elasticloadbalancing Describe SSLPolicies for load-balancer reconciliation; this demo may not use every optional integration. |
| 41 | `/Statement/1/Action/22` | Allow the controller to call elasticloadbalancing Describe Rules for load-balancer reconciliation; this demo may not use every optional integration. |
| 42 | `/Statement/1/Action/23` | Allow the controller to call elasticloadbalancing Describe Target Groups for load-balancer reconciliation; this demo may not use every optional integration. |
| 43 | `/Statement/1/Action/24` | Allow the controller to call elasticloadbalancing Describe Target Group Attributes for load-balancer reconciliation; this demo may not use every optional integration. |
| 44 | `/Statement/1/Action/25` | Allow the controller to call elasticloadbalancing Describe Target Health for load-balancer reconciliation; this demo may not use every optional integration. |
| 45 | `/Statement/1/Action/26` | Allow the controller to call elasticloadbalancing Describe Tags for load-balancer reconciliation; this demo may not use every optional integration. |
| 46 | `/Statement/1/Action/27` | Allow the controller to call elasticloadbalancing Describe Trust Stores for load-balancer reconciliation; this demo may not use every optional integration. |
| 47 | `/Statement/1/Action/28` | Allow the controller to call elasticloadbalancing Describe Listener Attributes for load-balancer reconciliation; this demo may not use every optional integration. |
| 48 | `/Statement/1/Action/29` | Allow the controller to call elasticloadbalancing Describe Capacity Reservation for load-balancer reconciliation; this demo may not use every optional integration. |
| 49 | `/Statement/1/Action` | Finish this list. |
| 50 | `/Statement/1/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 51 | `/Statement/1` | Finish this object; its named fields are complete. |
| 52 | `/Statement/2` | Start an object containing named fields. |
| 53 | `/Statement/2/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 54 | `/Statement/2/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 55 | `/Statement/2/Action/0` | Allow the controller to call cognito-idp Describe User Pool Client for load-balancer reconciliation; this demo may not use every optional integration. |
| 56 | `/Statement/2/Action/1` | Allow the controller to call acm List Certificates for load-balancer reconciliation; this demo may not use every optional integration. |
| 57 | `/Statement/2/Action/2` | Allow the controller to call acm Describe Certificate for load-balancer reconciliation; this demo may not use every optional integration. |
| 58 | `/Statement/2/Action/3` | Allow the controller to call iam List Server Certificates for load-balancer reconciliation; this demo may not use every optional integration. |
| 59 | `/Statement/2/Action/4` | Allow the controller to call iam Get Server Certificate for load-balancer reconciliation; this demo may not use every optional integration. |
| 60 | `/Statement/2/Action/5` | Allow the controller to call waf-regional Get Web ACL for load-balancer reconciliation; this demo may not use every optional integration. |
| 61 | `/Statement/2/Action/6` | Allow the controller to call waf-regional Get Web ACLFor Resource for load-balancer reconciliation; this demo may not use every optional integration. |
| 62 | `/Statement/2/Action/7` | Allow the controller to call waf-regional Associate Web ACL for load-balancer reconciliation; this demo may not use every optional integration. |
| 63 | `/Statement/2/Action/8` | Allow the controller to call waf-regional Disassociate Web ACL for load-balancer reconciliation; this demo may not use every optional integration. |
| 64 | `/Statement/2/Action/9` | Allow the controller to call wafv2 Get Web ACL for load-balancer reconciliation; this demo may not use every optional integration. |
| 65 | `/Statement/2/Action/10` | Allow the controller to call wafv2 Get Web ACLFor Resource for load-balancer reconciliation; this demo may not use every optional integration. |
| 66 | `/Statement/2/Action/11` | Allow the controller to call wafv2 Associate Web ACL for load-balancer reconciliation; this demo may not use every optional integration. |
| 67 | `/Statement/2/Action/12` | Allow the controller to call wafv2 Disassociate Web ACL for load-balancer reconciliation; this demo may not use every optional integration. |
| 68 | `/Statement/2/Action/13` | Allow the controller to call shield Get Subscription State for load-balancer reconciliation; this demo may not use every optional integration. |
| 69 | `/Statement/2/Action/14` | Allow the controller to call shield Describe Protection for load-balancer reconciliation; this demo may not use every optional integration. |
| 70 | `/Statement/2/Action/15` | Allow the controller to call shield Create Protection for load-balancer reconciliation; this demo may not use every optional integration. |
| 71 | `/Statement/2/Action/16` | Allow the controller to call shield Delete Protection for load-balancer reconciliation; this demo may not use every optional integration. |
| 72 | `/Statement/2/Action` | Finish this list. |
| 73 | `/Statement/2/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 74 | `/Statement/2` | Finish this object; its named fields are complete. |
| 75 | `/Statement/3` | Start an object containing named fields. |
| 76 | `/Statement/3/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 77 | `/Statement/3/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 78 | `/Statement/3/Action/0` | Allow the controller to call ec2 Authorize Security Group Ingress for load-balancer reconciliation; this demo may not use every optional integration. |
| 79 | `/Statement/3/Action/1` | Allow the controller to call ec2 Revoke Security Group Ingress for load-balancer reconciliation; this demo may not use every optional integration. |
| 80 | `/Statement/3/Action` | Finish this list. |
| 81 | `/Statement/3/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 82 | `/Statement/3` | Finish this object; its named fields are complete. |
| 83 | `/Statement/4` | Start an object containing named fields. |
| 84 | `/Statement/4/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 85 | `/Statement/4/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 86 | `/Statement/4/Action/0` | Allow the controller to call ec2 Create Security Group for load-balancer reconciliation; this demo may not use every optional integration. |
| 87 | `/Statement/4/Action` | Finish this list. |
| 88 | `/Statement/4/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 89 | `/Statement/4` | Finish this object; its named fields are complete. |
| 90 | `/Statement/5` | Start an object containing named fields. |
| 91 | `/Statement/5/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 92 | `/Statement/5/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 93 | `/Statement/5/Action/0` | Allow the controller to call ec2 Create Tags for load-balancer reconciliation; this demo may not use every optional integration. |
| 94 | `/Statement/5/Action` | Finish this list. |
| 95 | `/Statement/5/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 96 | `/Statement/5/Condition` | Further restrict when this statement applies. Start an object containing named fields. |
| 97 | `/Statement/5/Condition/StringEquals` | Require an exact string match for the following claim or condition values. Start an object containing named fields. |
| 98 | `/Statement/5/Condition/StringEquals/ec2:CreateAction` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. |
| 99 | `/Statement/5/Condition/StringEquals` | Finish this object; its named fields are complete. |
| 100 | `/Statement/5/Condition/Null` | Test whether a condition key is absent: true means absent, false means present. Start an object containing named fields. |
| 101 | `/Statement/5/Condition/Null/aws:RequestTag~1elbv2.k8s.aws~1cluster` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. |
| 102 | `/Statement/5/Condition/Null` | Finish this object; its named fields are complete. |
| 103 | `/Statement/5/Condition` | Finish this object; its named fields are complete. |
| 104 | `/Statement/5` | Finish this object; its named fields are complete. |
| 105 | `/Statement/6` | Start an object containing named fields. |
| 106 | `/Statement/6/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 107 | `/Statement/6/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 108 | `/Statement/6/Action/0` | Allow the controller to call ec2 Create Tags for load-balancer reconciliation; this demo may not use every optional integration. |
| 109 | `/Statement/6/Action/1` | Allow the controller to call ec2 Delete Tags for load-balancer reconciliation; this demo may not use every optional integration. |
| 110 | `/Statement/6/Action` | Finish this list. |
| 111 | `/Statement/6/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 112 | `/Statement/6/Condition` | Further restrict when this statement applies. Start an object containing named fields. |
| 113 | `/Statement/6/Condition/Null` | Test whether a condition key is absent: true means absent, false means present. Start an object containing named fields. |
| 114 | `/Statement/6/Condition/Null/aws:RequestTag~1elbv2.k8s.aws~1cluster` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. |
| 115 | `/Statement/6/Condition/Null/aws:ResourceTag~1elbv2.k8s.aws~1cluster` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. |
| 116 | `/Statement/6/Condition/Null` | Finish this object; its named fields are complete. |
| 117 | `/Statement/6/Condition` | Finish this object; its named fields are complete. |
| 118 | `/Statement/6` | Finish this object; its named fields are complete. |
| 119 | `/Statement/7` | Start an object containing named fields. |
| 120 | `/Statement/7/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 121 | `/Statement/7/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 122 | `/Statement/7/Action/0` | Allow the controller to call ec2 Authorize Security Group Ingress for load-balancer reconciliation; this demo may not use every optional integration. |
| 123 | `/Statement/7/Action/1` | Allow the controller to call ec2 Revoke Security Group Ingress for load-balancer reconciliation; this demo may not use every optional integration. |
| 124 | `/Statement/7/Action/2` | Allow the controller to call ec2 Delete Security Group for load-balancer reconciliation; this demo may not use every optional integration. |
| 125 | `/Statement/7/Action` | Finish this list. |
| 126 | `/Statement/7/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 127 | `/Statement/7/Condition` | Further restrict when this statement applies. Start an object containing named fields. |
| 128 | `/Statement/7/Condition/Null` | Test whether a condition key is absent: true means absent, false means present. Start an object containing named fields. |
| 129 | `/Statement/7/Condition/Null/aws:ResourceTag~1elbv2.k8s.aws~1cluster` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. |
| 130 | `/Statement/7/Condition/Null` | Finish this object; its named fields are complete. |
| 131 | `/Statement/7/Condition` | Finish this object; its named fields are complete. |
| 132 | `/Statement/7` | Finish this object; its named fields are complete. |
| 133 | `/Statement/8` | Start an object containing named fields. |
| 134 | `/Statement/8/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 135 | `/Statement/8/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 136 | `/Statement/8/Action/0` | Allow the controller to call elasticloadbalancing Create Load Balancer for load-balancer reconciliation; this demo may not use every optional integration. |
| 137 | `/Statement/8/Action/1` | Allow the controller to call elasticloadbalancing Create Target Group for load-balancer reconciliation; this demo may not use every optional integration. |
| 138 | `/Statement/8/Action` | Finish this list. |
| 139 | `/Statement/8/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 140 | `/Statement/8/Condition` | Further restrict when this statement applies. Start an object containing named fields. |
| 141 | `/Statement/8/Condition/Null` | Test whether a condition key is absent: true means absent, false means present. Start an object containing named fields. |
| 142 | `/Statement/8/Condition/Null/aws:RequestTag~1elbv2.k8s.aws~1cluster` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. |
| 143 | `/Statement/8/Condition/Null` | Finish this object; its named fields are complete. |
| 144 | `/Statement/8/Condition` | Finish this object; its named fields are complete. |
| 145 | `/Statement/8` | Finish this object; its named fields are complete. |
| 146 | `/Statement/9` | Start an object containing named fields. |
| 147 | `/Statement/9/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 148 | `/Statement/9/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 149 | `/Statement/9/Action/0` | Allow the controller to call elasticloadbalancing Create Listener for load-balancer reconciliation; this demo may not use every optional integration. |
| 150 | `/Statement/9/Action/1` | Allow the controller to call elasticloadbalancing Delete Listener for load-balancer reconciliation; this demo may not use every optional integration. |
| 151 | `/Statement/9/Action/2` | Allow the controller to call elasticloadbalancing Create Rule for load-balancer reconciliation; this demo may not use every optional integration. |
| 152 | `/Statement/9/Action/3` | Allow the controller to call elasticloadbalancing Delete Rule for load-balancer reconciliation; this demo may not use every optional integration. |
| 153 | `/Statement/9/Action` | Finish this list. |
| 154 | `/Statement/9/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 155 | `/Statement/9` | Finish this object; its named fields are complete. |
| 156 | `/Statement/10` | Start an object containing named fields. |
| 157 | `/Statement/10/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 158 | `/Statement/10/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 159 | `/Statement/10/Action/0` | Allow the controller to call elasticloadbalancing Add Tags for load-balancer reconciliation; this demo may not use every optional integration. |
| 160 | `/Statement/10/Action/1` | Allow the controller to call elasticloadbalancing Remove Tags for load-balancer reconciliation; this demo may not use every optional integration. |
| 161 | `/Statement/10/Action` | Finish this list. |
| 162 | `/Statement/10/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Start an ordered list of values/objects. |
| 163 | `/Statement/10/Resource/0` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 164 | `/Statement/10/Resource/1` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 165 | `/Statement/10/Resource/2` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 166 | `/Statement/10/Resource` | Finish this list. |
| 167 | `/Statement/10/Condition` | Further restrict when this statement applies. Start an object containing named fields. |
| 168 | `/Statement/10/Condition/Null` | Test whether a condition key is absent: true means absent, false means present. Start an object containing named fields. |
| 169 | `/Statement/10/Condition/Null/aws:RequestTag~1elbv2.k8s.aws~1cluster` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. |
| 170 | `/Statement/10/Condition/Null/aws:ResourceTag~1elbv2.k8s.aws~1cluster` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. |
| 171 | `/Statement/10/Condition/Null` | Finish this object; its named fields are complete. |
| 172 | `/Statement/10/Condition` | Finish this object; its named fields are complete. |
| 173 | `/Statement/10` | Finish this object; its named fields are complete. |
| 174 | `/Statement/11` | Start an object containing named fields. |
| 175 | `/Statement/11/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 176 | `/Statement/11/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 177 | `/Statement/11/Action/0` | Allow the controller to call elasticloadbalancing Add Tags for load-balancer reconciliation; this demo may not use every optional integration. |
| 178 | `/Statement/11/Action/1` | Allow the controller to call elasticloadbalancing Remove Tags for load-balancer reconciliation; this demo may not use every optional integration. |
| 179 | `/Statement/11/Action` | Finish this list. |
| 180 | `/Statement/11/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Start an ordered list of values/objects. |
| 181 | `/Statement/11/Resource/0` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 182 | `/Statement/11/Resource/1` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 183 | `/Statement/11/Resource/2` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 184 | `/Statement/11/Resource/3` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 185 | `/Statement/11/Resource` | Finish this list. |
| 186 | `/Statement/11` | Finish this object; its named fields are complete. |
| 187 | `/Statement/12` | Start an object containing named fields. |
| 188 | `/Statement/12/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 189 | `/Statement/12/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 190 | `/Statement/12/Action/0` | Allow the controller to call elasticloadbalancing Modify Load Balancer Attributes for load-balancer reconciliation; this demo may not use every optional integration. |
| 191 | `/Statement/12/Action/1` | Allow the controller to call elasticloadbalancing Set Ip Address Type for load-balancer reconciliation; this demo may not use every optional integration. |
| 192 | `/Statement/12/Action/2` | Allow the controller to call elasticloadbalancing Set Security Groups for load-balancer reconciliation; this demo may not use every optional integration. |
| 193 | `/Statement/12/Action/3` | Allow the controller to call elasticloadbalancing Set Subnets for load-balancer reconciliation; this demo may not use every optional integration. |
| 194 | `/Statement/12/Action/4` | Allow the controller to call elasticloadbalancing Delete Load Balancer for load-balancer reconciliation; this demo may not use every optional integration. |
| 195 | `/Statement/12/Action/5` | Allow the controller to call elasticloadbalancing Modify Target Group for load-balancer reconciliation; this demo may not use every optional integration. |
| 196 | `/Statement/12/Action/6` | Allow the controller to call elasticloadbalancing Modify Target Group Attributes for load-balancer reconciliation; this demo may not use every optional integration. |
| 197 | `/Statement/12/Action/7` | Allow the controller to call elasticloadbalancing Delete Target Group for load-balancer reconciliation; this demo may not use every optional integration. |
| 198 | `/Statement/12/Action/8` | Allow the controller to call elasticloadbalancing Modify Listener Attributes for load-balancer reconciliation; this demo may not use every optional integration. |
| 199 | `/Statement/12/Action/9` | Allow the controller to call elasticloadbalancing Modify Capacity Reservation for load-balancer reconciliation; this demo may not use every optional integration. |
| 200 | `/Statement/12/Action/10` | Allow the controller to call elasticloadbalancing Modify Ip Pools for load-balancer reconciliation; this demo may not use every optional integration. |
| 201 | `/Statement/12/Action` | Finish this list. |
| 202 | `/Statement/12/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 203 | `/Statement/12/Condition` | Further restrict when this statement applies. Start an object containing named fields. |
| 204 | `/Statement/12/Condition/Null` | Test whether a condition key is absent: true means absent, false means present. Start an object containing named fields. |
| 205 | `/Statement/12/Condition/Null/aws:ResourceTag~1elbv2.k8s.aws~1cluster` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. |
| 206 | `/Statement/12/Condition/Null` | Finish this object; its named fields are complete. |
| 207 | `/Statement/12/Condition` | Finish this object; its named fields are complete. |
| 208 | `/Statement/12` | Finish this object; its named fields are complete. |
| 209 | `/Statement/13` | Start an object containing named fields. |
| 210 | `/Statement/13/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 211 | `/Statement/13/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 212 | `/Statement/13/Action/0` | Allow the controller to call elasticloadbalancing Add Tags for load-balancer reconciliation; this demo may not use every optional integration. |
| 213 | `/Statement/13/Action` | Finish this list. |
| 214 | `/Statement/13/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Start an ordered list of values/objects. |
| 215 | `/Statement/13/Resource/0` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 216 | `/Statement/13/Resource/1` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 217 | `/Statement/13/Resource/2` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 218 | `/Statement/13/Resource` | Finish this list. |
| 219 | `/Statement/13/Condition` | Further restrict when this statement applies. Start an object containing named fields. |
| 220 | `/Statement/13/Condition/StringEquals` | Require an exact string match for the following claim or condition values. Start an object containing named fields. |
| 221 | `/Statement/13/Condition/StringEquals/elasticloadbalancing:CreateAction` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. Start an ordered list of values/objects. |
| 222 | `/Statement/13/Condition/StringEquals/elasticloadbalancing:CreateAction/0` | Use this exact configuration value in the surrounding field. |
| 223 | `/Statement/13/Condition/StringEquals/elasticloadbalancing:CreateAction/1` | Use this exact configuration value in the surrounding field. |
| 224 | `/Statement/13/Condition/StringEquals/elasticloadbalancing:CreateAction` | Finish this list. |
| 225 | `/Statement/13/Condition/StringEquals` | Finish this object; its named fields are complete. |
| 226 | `/Statement/13/Condition/Null` | Test whether a condition key is absent: true means absent, false means present. Start an object containing named fields. |
| 227 | `/Statement/13/Condition/Null/aws:RequestTag~1elbv2.k8s.aws~1cluster` | Require this AWS request/resource tag or service context; Null false means the key must exist, Null true means it is absent. |
| 228 | `/Statement/13/Condition/Null` | Finish this object; its named fields are complete. |
| 229 | `/Statement/13/Condition` | Finish this object; its named fields are complete. |
| 230 | `/Statement/13` | Finish this object; its named fields are complete. |
| 231 | `/Statement/14` | Start an object containing named fields. |
| 232 | `/Statement/14/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 233 | `/Statement/14/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 234 | `/Statement/14/Action/0` | Allow the controller to call elasticloadbalancing Register Targets for load-balancer reconciliation; this demo may not use every optional integration. |
| 235 | `/Statement/14/Action/1` | Allow the controller to call elasticloadbalancing Deregister Targets for load-balancer reconciliation; this demo may not use every optional integration. |
| 236 | `/Statement/14/Action` | Finish this list. |
| 237 | `/Statement/14/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 238 | `/Statement/14` | Finish this object; its named fields are complete. |
| 239 | `/Statement/15` | Start an object containing named fields. |
| 240 | `/Statement/15/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 241 | `/Statement/15/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 242 | `/Statement/15/Action/0` | Allow the controller to call elasticloadbalancing Set Web Acl for load-balancer reconciliation; this demo may not use every optional integration. |
| 243 | `/Statement/15/Action/1` | Allow the controller to call elasticloadbalancing Modify Listener for load-balancer reconciliation; this demo may not use every optional integration. |
| 244 | `/Statement/15/Action/2` | Allow the controller to call elasticloadbalancing Add Listener Certificates for load-balancer reconciliation; this demo may not use every optional integration. |
| 245 | `/Statement/15/Action/3` | Allow the controller to call elasticloadbalancing Remove Listener Certificates for load-balancer reconciliation; this demo may not use every optional integration. |
| 246 | `/Statement/15/Action/4` | Allow the controller to call elasticloadbalancing Modify Rule for load-balancer reconciliation; this demo may not use every optional integration. |
| 247 | `/Statement/15/Action/5` | Allow the controller to call elasticloadbalancing Set Rule Priorities for load-balancer reconciliation; this demo may not use every optional integration. |
| 248 | `/Statement/15/Action` | Finish this list. |
| 249 | `/Statement/15/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Match all resources/principals at this position; read the surrounding statement and conditions for its scope. |
| 250 | `/Statement/15` | Finish this object; its named fields are complete. |
| 251 | `/Statement` | Finish this list. |
| 252 | `/` | Finish this object; its named fields are complete. |

## infra/terraform/s3/generated/runtime-actions.json

This is the approved runtime action list loaded by main.tf: GetObject reads a PDF and PutObject uploads a PDF. Terraform further restricts these two actions to the matching dev/pdfs/* or prod/pdfs/* prefix. No listing, deleting, ACL administration or KMS access is granted by this list.

| Source line | JSON field/path | Explanation |
| --- | --- | --- |
| 1 | `/` | Start an ordered list of values/objects. |
| 2 | `/0` | Read the bytes of an allowed PDF object. |
| 3 | `/1` | Write the bytes of an allowed PDF object. |
| 4 | `/` | Finish this list. |

## infra/terraform/s3/generated/autopilot-policy.json

This is the generated analysis baseline from IAM Policy Autopilot, NOT the policy deployed on application roles. It deliberately remains unedited as generated evidence. SDK analysis can include optional features such as KMS, ACLs, object retention and Object Lambda; the smaller runtime-actions.json list is what Terraform actually uses.

| Source line | JSON field/path | Explanation |
| --- | --- | --- |
| 1 | `/` | Start an object containing named fields. |
| 2 | `/Policies` | Contain the policies generated by the analysis tool, not necessarily deployed permissions. Start an ordered list of values/objects. |
| 3 | `/Policies/0` | Start an object containing named fields. |
| 4 | `/Policies/0/Policy` | Contain one generated IAM policy document. Start an object containing named fields. |
| 5 | `/Policies/0/Policy/Id` | Give this generated policy a descriptive identifier; it grants no permission by itself. |
| 6 | `/Policies/0/Policy/Version` | Select IAM policy language version 2012-10-17; this is not a release date for the application. |
| 7 | `/Policies/0/Policy/Statement` | Start the list of IAM permission/trust statements; AWS evaluates all applicable statements. Start an ordered list of values/objects. |
| 8 | `/Policies/0/Policy/Statement/0` | Start an object containing named fields. |
| 9 | `/Policies/0/Policy/Statement/0/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 10 | `/Policies/0/Policy/Statement/0/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 11 | `/Policies/0/Policy/Statement/0/Action/0` | Permit KMS decryption for the generated baseline's optional KMS-backed storage path; not deployed for this SSE-S3 app. |
| 12 | `/Policies/0/Policy/Statement/0/Action/1` | Permit KMS data-key generation in the baseline's optional KMS storage path; not deployed for this SSE-S3 app. |
| 13 | `/Policies/0/Policy/Statement/0/Action` | Finish this list. |
| 14 | `/Policies/0/Policy/Statement/0/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Start an ordered list of values/objects. |
| 15 | `/Policies/0/Policy/Statement/0/Resource/0` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 16 | `/Policies/0/Policy/Statement/0/Resource` | Finish this list. |
| 17 | `/Policies/0/Policy/Statement/0/Condition` | Further restrict when this statement applies. Start an object containing named fields. |
| 18 | `/Policies/0/Policy/Statement/0/Condition/StringEquals` | Require an exact string match for the following claim or condition values. Start an object containing named fields. |
| 19 | `/Policies/0/Policy/Statement/0/Condition/StringEquals/kms:ViaService` | Constrain generated-baseline KMS operations to the regional S3 service. Start an ordered list of values/objects. |
| 20 | `/Policies/0/Policy/Statement/0/Condition/StringEquals/kms:ViaService/0` | Restrict this generated KMS-baseline condition to calls made through S3 in Mumbai. |
| 21 | `/Policies/0/Policy/Statement/0/Condition/StringEquals/kms:ViaService` | Finish this list. |
| 22 | `/Policies/0/Policy/Statement/0/Condition/StringEquals` | Finish this object; its named fields are complete. |
| 23 | `/Policies/0/Policy/Statement/0/Condition` | Finish this object; its named fields are complete. |
| 24 | `/Policies/0/Policy/Statement/0` | Finish this object; its named fields are complete. |
| 25 | `/Policies/0/Policy/Statement/1` | Start an object containing named fields. |
| 26 | `/Policies/0/Policy/Statement/1/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 27 | `/Policies/0/Policy/Statement/1/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 28 | `/Policies/0/Policy/Statement/1/Action/0` | Read the bytes of an allowed PDF object. |
| 29 | `/Policies/0/Policy/Statement/1/Action/1` | Optional S3 capability reported by source analysis; this broader baseline action is not deployed in runtime-actions.json. |
| 30 | `/Policies/0/Policy/Statement/1/Action/2` | Optional S3 capability reported by source analysis; this broader baseline action is not deployed in runtime-actions.json. |
| 31 | `/Policies/0/Policy/Statement/1/Action/3` | Optional S3 capability reported by source analysis; this broader baseline action is not deployed in runtime-actions.json. |
| 32 | `/Policies/0/Policy/Statement/1/Action/4` | Optional S3 capability reported by source analysis; this broader baseline action is not deployed in runtime-actions.json. |
| 33 | `/Policies/0/Policy/Statement/1/Action/5` | Write the bytes of an allowed PDF object. |
| 34 | `/Policies/0/Policy/Statement/1/Action/6` | Optional S3 capability reported by source analysis; this broader baseline action is not deployed in runtime-actions.json. |
| 35 | `/Policies/0/Policy/Statement/1/Action/7` | Optional S3 capability reported by source analysis; this broader baseline action is not deployed in runtime-actions.json. |
| 36 | `/Policies/0/Policy/Statement/1/Action/8` | Optional S3 capability reported by source analysis; this broader baseline action is not deployed in runtime-actions.json. |
| 37 | `/Policies/0/Policy/Statement/1/Action/9` | Optional S3 capability reported by source analysis; this broader baseline action is not deployed in runtime-actions.json. |
| 38 | `/Policies/0/Policy/Statement/1/Action` | Finish this list. |
| 39 | `/Policies/0/Policy/Statement/1/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Start an ordered list of values/objects. |
| 40 | `/Policies/0/Policy/Statement/1/Resource/0` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 41 | `/Policies/0/Policy/Statement/1/Resource/1` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 42 | `/Policies/0/Policy/Statement/1/Resource` | Finish this list. |
| 43 | `/Policies/0/Policy/Statement/1` | Finish this object; its named fields are complete. |
| 44 | `/Policies/0/Policy/Statement/2` | Start an object containing named fields. |
| 45 | `/Policies/0/Policy/Statement/2/Effect` | Choose Allow or Deny for this statement, subject to its actions, resources and conditions. |
| 46 | `/Policies/0/Policy/Statement/2/Action` | List the AWS API permissions or STS assumption action governed by this statement. Start an ordered list of values/objects. |
| 47 | `/Policies/0/Policy/Statement/2/Action/0` | Optional S3 capability reported by source analysis; this broader baseline action is not deployed in runtime-actions.json. |
| 48 | `/Policies/0/Policy/Statement/2/Action/1` | Optional S3 capability reported by source analysis; this broader baseline action is not deployed in runtime-actions.json. |
| 49 | `/Policies/0/Policy/Statement/2/Action` | Finish this list. |
| 50 | `/Policies/0/Policy/Statement/2/Resource` | Limit the AWS resources these permissions target; * applies broadly, subject to conditions. Start an ordered list of values/objects. |
| 51 | `/Policies/0/Policy/Statement/2/Resource/0` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 52 | `/Policies/0/Policy/Statement/2/Resource/1` | Use this exact AWS resource/provider ARN or the wildcard resource scope shown; the enclosing statement determines its purpose. |
| 53 | `/Policies/0/Policy/Statement/2/Resource` | Finish this list. |
| 54 | `/Policies/0/Policy/Statement/2` | Finish this object; its named fields are complete. |
| 55 | `/Policies/0/Policy/Statement` | Finish this list. |
| 56 | `/Policies/0/Policy` | Finish this object; its named fields are complete. |
| 57 | `/Policies/0/PolicyType` | Identify this generated policy as an identity-based policy. |
| 58 | `/Policies/0` | Finish this object; its named fields are complete. |
| 59 | `/Policies` | Finish this list. |
| 60 | `/` | Finish this object; its named fields are complete. |

## infra/logging/dashboard.json

This dashboard queries the in-cluster Loki datasource with UID loki. Helm mounts it into local Grafana. Panels show successful upload counts, upload proof, S3 errors, application logs and Istio sidecar logs. It creates no alert rules.

| Source line | JSON field/path | Explanation |
| --- | --- | --- |
| 1 | `/` | Start an object containing named fields. |
| 2 | `/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 3 | `/title` | Set the readable dashboard/panel title. |
| 4 | `/schemaVersion` | Declare the dashboard JSON schema understood by Grafana. |
| 5 | `/version` | Track this dashboard document's revision. |
| 6 | `/refresh` | Refresh panel queries automatically every ten seconds. |
| 7 | `/time` | Set the default visible query time range. Start an object containing named fields. |
| 8 | `/time/from` | Start the default range thirty minutes before now. |
| 9 | `/time/to` | End the default range at the current time. |
| 10 | `/time` | Finish this object; its named fields are complete. |
| 11 | `/tags` | Attach search labels so this dashboard is easier to find. Start an ordered list of values/objects. |
| 12 | `/tags/0` | Attach this dashboard search tag; it does not grant access or change collection. |
| 13 | `/tags/1` | Attach this dashboard search tag; it does not grant access or change collection. |
| 14 | `/tags/2` | Attach this dashboard search tag; it does not grant access or change collection. |
| 15 | `/tags` | Finish this list. |
| 16 | `/templating` | Configure dashboard variables such as the environment selector. Start an object containing named fields. |
| 17 | `/templating/list` | Contain variable definitions or legend configuration entries for this section. Start an ordered list of values/objects. |
| 18 | `/templating/list/0` | Start an object containing named fields. |
| 19 | `/templating/list/0/name` | Set the internal variable/component name referenced by other settings. |
| 20 | `/templating/list/0/label` | Set the user-visible label for the environment selector. |
| 21 | `/templating/list/0/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 22 | `/templating/list/0/query` | Provide the custom variable options dev and prod. |
| 23 | `/templating/list/0/current` | Set the initially selected variable option. Start an object containing named fields. |
| 24 | `/templating/list/0/current/text` | Set the displayed option text, such as All. |
| 25 | `/templating/list/0/current/value` | Set the machine value corresponding to the selected option. |
| 26 | `/templating/list/0/current` | Finish this object; its named fields are complete. |
| 27 | `/templating/list/0/includeAll` | Offer an All option in the namespace/environment selector. |
| 28 | `/templating/list/0/allValue` | Expand All to the regular expression dev\|prod for the Loki namespace matcher. |
| 29 | `/templating/list/0/multi` | Choose whether multiple custom options can be selected independently. |
| 30 | `/templating/list/0/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an ordered list of values/objects. Finish this list. |
| 31 | `/templating/list/0` | Finish this object; its named fields are complete. |
| 32 | `/templating/list` | Finish this list. |
| 33 | `/templating` | Finish this object; its named fields are complete. |
| 34 | `/panels` | Contain the five log/metric visualization definitions. Start an ordered list of values/objects. |
| 35 | `/panels/0` | Start an object containing named fields. |
| 36 | `/panels/0/id` | Give this panel a unique numeric ID within the dashboard. |
| 37 | `/panels/0/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 38 | `/panels/0/title` | Set the readable dashboard/panel title. |
| 39 | `/panels/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 40 | `/panels/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 41 | `/panels/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 42 | `/panels/0/datasource` | Finish this object; its named fields are complete. |
| 43 | `/panels/0/gridPos` | Place and size the panel within Grafana's 24-column dashboard grid. Start an object containing named fields. |
| 44 | `/panels/0/gridPos/h` | Set panel height in dashboard grid units. |
| 45 | `/panels/0/gridPos/w` | Set panel width; 24 spans the entire dashboard. |
| 46 | `/panels/0/gridPos/x` | Set horizontal grid position; zero aligns the panel with the left edge. |
| 47 | `/panels/0/gridPos/y` | Set vertical grid position to place panels one below another. |
| 48 | `/panels/0/gridPos` | Finish this object; its named fields are complete. |
| 49 | `/panels/0/targets` | Contain LogQL queries executed by the panel. Start an ordered list of values/objects. |
| 50 | `/panels/0/targets/0` | Start an object containing named fields. |
| 51 | `/panels/0/targets/0/refId` | Name this query A so Grafana can identify its returned data. |
| 52 | `/panels/0/targets/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 53 | `/panels/0/targets/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 54 | `/panels/0/targets/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 55 | `/panels/0/targets/0/datasource` | Finish this object; its named fields are complete. |
| 56 | `/panels/0/targets/0/expr` | Define the LogQL query: select the app/environment/container, then filter or count its logs. |
| 57 | `/panels/0/targets/0/queryType` | Use a range query to show log lines or counts across the selected dashboard interval. |
| 58 | `/panels/0/targets/0/editorMode` | Display the query as editable LogQL code rather than a visual query builder. |
| 59 | `/panels/0/targets/0` | Finish this object; its named fields are complete. |
| 60 | `/panels/0/targets` | Finish this list. |
| 61 | `/panels/0/fieldConfig` | Configure how numeric results are displayed. Start an object containing named fields. |
| 62 | `/panels/0/fieldConfig/defaults` | Apply these display settings to all numeric fields in the panel. Start an object containing named fields. |
| 63 | `/panels/0/fieldConfig/defaults/min` | Start the upload-count chart scale at zero. |
| 64 | `/panels/0/fieldConfig/defaults` | Finish this object; its named fields are complete. |
| 65 | `/panels/0/fieldConfig/overrides` | Apply no field-specific exceptions when this list is empty. Start an ordered list of values/objects. Finish this list. |
| 66 | `/panels/0/fieldConfig` | Finish this object; its named fields are complete. |
| 67 | `/panels/0/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an object containing named fields. |
| 68 | `/panels/0/options/legend` | Configure how the time-series environment labels are displayed. Start an object containing named fields. |
| 69 | `/panels/0/options/legend/displayMode` | Show the chart legend as a list. |
| 70 | `/panels/0/options/legend/placement` | Place the chart legend below the graph. |
| 71 | `/panels/0/options/legend` | Finish this object; its named fields are complete. |
| 72 | `/panels/0/options` | Finish this object; its named fields are complete. |
| 73 | `/panels/0` | Finish this object; its named fields are complete. |
| 74 | `/panels/1` | Start an object containing named fields. |
| 75 | `/panels/1/id` | Give this panel a unique numeric ID within the dashboard. |
| 76 | `/panels/1/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 77 | `/panels/1/title` | Set the readable dashboard/panel title. |
| 78 | `/panels/1/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 79 | `/panels/1/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 80 | `/panels/1/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 81 | `/panels/1/datasource` | Finish this object; its named fields are complete. |
| 82 | `/panels/1/gridPos` | Place and size the panel within Grafana's 24-column dashboard grid. Start an object containing named fields. |
| 83 | `/panels/1/gridPos/h` | Set panel height in dashboard grid units. |
| 84 | `/panels/1/gridPos/w` | Set panel width; 24 spans the entire dashboard. |
| 85 | `/panels/1/gridPos/x` | Set horizontal grid position; zero aligns the panel with the left edge. |
| 86 | `/panels/1/gridPos/y` | Set vertical grid position to place panels one below another. |
| 87 | `/panels/1/gridPos` | Finish this object; its named fields are complete. |
| 88 | `/panels/1/targets` | Contain LogQL queries executed by the panel. Start an ordered list of values/objects. |
| 89 | `/panels/1/targets/0` | Start an object containing named fields. |
| 90 | `/panels/1/targets/0/refId` | Name this query A so Grafana can identify its returned data. |
| 91 | `/panels/1/targets/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 92 | `/panels/1/targets/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 93 | `/panels/1/targets/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 94 | `/panels/1/targets/0/datasource` | Finish this object; its named fields are complete. |
| 95 | `/panels/1/targets/0/expr` | Define the LogQL query: select the app/environment/container, then filter or count its logs. |
| 96 | `/panels/1/targets/0/queryType` | Use a range query to show log lines or counts across the selected dashboard interval. |
| 97 | `/panels/1/targets/0/editorMode` | Display the query as editable LogQL code rather than a visual query builder. |
| 98 | `/panels/1/targets/0` | Finish this object; its named fields are complete. |
| 99 | `/panels/1/targets` | Finish this list. |
| 100 | `/panels/1/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an object containing named fields. |
| 101 | `/panels/1/options/showTime` | Display each log entry's timestamp. |
| 102 | `/panels/1/options/showLabels` | Display stream labels such as namespace, pod and container. |
| 103 | `/panels/1/options/sortOrder` | Show the newest matching log lines first. |
| 104 | `/panels/1/options/wrapLogMessage` | Wrap long messages rather than clipping them horizontally. |
| 105 | `/panels/1/options/enableLogDetails` | Allow opening a log line to inspect its labels and message. |
| 106 | `/panels/1/options` | Finish this object; its named fields are complete. |
| 107 | `/panels/1` | Finish this object; its named fields are complete. |
| 108 | `/panels/2` | Start an object containing named fields. |
| 109 | `/panels/2/id` | Give this panel a unique numeric ID within the dashboard. |
| 110 | `/panels/2/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 111 | `/panels/2/title` | Set the readable dashboard/panel title. |
| 112 | `/panels/2/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 113 | `/panels/2/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 114 | `/panels/2/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 115 | `/panels/2/datasource` | Finish this object; its named fields are complete. |
| 116 | `/panels/2/gridPos` | Place and size the panel within Grafana's 24-column dashboard grid. Start an object containing named fields. |
| 117 | `/panels/2/gridPos/h` | Set panel height in dashboard grid units. |
| 118 | `/panels/2/gridPos/w` | Set panel width; 24 spans the entire dashboard. |
| 119 | `/panels/2/gridPos/x` | Set horizontal grid position; zero aligns the panel with the left edge. |
| 120 | `/panels/2/gridPos/y` | Set vertical grid position to place panels one below another. |
| 121 | `/panels/2/gridPos` | Finish this object; its named fields are complete. |
| 122 | `/panels/2/targets` | Contain LogQL queries executed by the panel. Start an ordered list of values/objects. |
| 123 | `/panels/2/targets/0` | Start an object containing named fields. |
| 124 | `/panels/2/targets/0/refId` | Name this query A so Grafana can identify its returned data. |
| 125 | `/panels/2/targets/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 126 | `/panels/2/targets/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 127 | `/panels/2/targets/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 128 | `/panels/2/targets/0/datasource` | Finish this object; its named fields are complete. |
| 129 | `/panels/2/targets/0/expr` | Define the LogQL query: select the app/environment/container, then filter or count its logs. |
| 130 | `/panels/2/targets/0/queryType` | Use a range query to show log lines or counts across the selected dashboard interval. |
| 131 | `/panels/2/targets/0/editorMode` | Display the query as editable LogQL code rather than a visual query builder. |
| 132 | `/panels/2/targets/0` | Finish this object; its named fields are complete. |
| 133 | `/panels/2/targets` | Finish this list. |
| 134 | `/panels/2/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an object containing named fields. |
| 135 | `/panels/2/options/showTime` | Display each log entry's timestamp. |
| 136 | `/panels/2/options/showLabels` | Display stream labels such as namespace, pod and container. |
| 137 | `/panels/2/options/sortOrder` | Show the newest matching log lines first. |
| 138 | `/panels/2/options/wrapLogMessage` | Wrap long messages rather than clipping them horizontally. |
| 139 | `/panels/2/options/enableLogDetails` | Allow opening a log line to inspect its labels and message. |
| 140 | `/panels/2/options` | Finish this object; its named fields are complete. |
| 141 | `/panels/2` | Finish this object; its named fields are complete. |
| 142 | `/panels/3` | Start an object containing named fields. |
| 143 | `/panels/3/id` | Give this panel a unique numeric ID within the dashboard. |
| 144 | `/panels/3/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 145 | `/panels/3/title` | Set the readable dashboard/panel title. |
| 146 | `/panels/3/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 147 | `/panels/3/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 148 | `/panels/3/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 149 | `/panels/3/datasource` | Finish this object; its named fields are complete. |
| 150 | `/panels/3/gridPos` | Place and size the panel within Grafana's 24-column dashboard grid. Start an object containing named fields. |
| 151 | `/panels/3/gridPos/h` | Set panel height in dashboard grid units. |
| 152 | `/panels/3/gridPos/w` | Set panel width; 24 spans the entire dashboard. |
| 153 | `/panels/3/gridPos/x` | Set horizontal grid position; zero aligns the panel with the left edge. |
| 154 | `/panels/3/gridPos/y` | Set vertical grid position to place panels one below another. |
| 155 | `/panels/3/gridPos` | Finish this object; its named fields are complete. |
| 156 | `/panels/3/targets` | Contain LogQL queries executed by the panel. Start an ordered list of values/objects. |
| 157 | `/panels/3/targets/0` | Start an object containing named fields. |
| 158 | `/panels/3/targets/0/refId` | Name this query A so Grafana can identify its returned data. |
| 159 | `/panels/3/targets/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 160 | `/panels/3/targets/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 161 | `/panels/3/targets/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 162 | `/panels/3/targets/0/datasource` | Finish this object; its named fields are complete. |
| 163 | `/panels/3/targets/0/expr` | Define the LogQL query: select the app/environment/container, then filter or count its logs. |
| 164 | `/panels/3/targets/0/queryType` | Use a range query to show log lines or counts across the selected dashboard interval. |
| 165 | `/panels/3/targets/0/editorMode` | Display the query as editable LogQL code rather than a visual query builder. |
| 166 | `/panels/3/targets/0` | Finish this object; its named fields are complete. |
| 167 | `/panels/3/targets` | Finish this list. |
| 168 | `/panels/3/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an object containing named fields. |
| 169 | `/panels/3/options/showTime` | Display each log entry's timestamp. |
| 170 | `/panels/3/options/showLabels` | Display stream labels such as namespace, pod and container. |
| 171 | `/panels/3/options/sortOrder` | Show the newest matching log lines first. |
| 172 | `/panels/3/options/wrapLogMessage` | Wrap long messages rather than clipping them horizontally. |
| 173 | `/panels/3/options/enableLogDetails` | Allow opening a log line to inspect its labels and message. |
| 174 | `/panels/3/options` | Finish this object; its named fields are complete. |
| 175 | `/panels/3` | Finish this object; its named fields are complete. |
| 176 | `/panels/4` | Start an object containing named fields. |
| 177 | `/panels/4/id` | Give this panel a unique numeric ID within the dashboard. |
| 178 | `/panels/4/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 179 | `/panels/4/title` | Set the readable dashboard/panel title. |
| 180 | `/panels/4/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 181 | `/panels/4/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 182 | `/panels/4/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 183 | `/panels/4/datasource` | Finish this object; its named fields are complete. |
| 184 | `/panels/4/gridPos` | Place and size the panel within Grafana's 24-column dashboard grid. Start an object containing named fields. |
| 185 | `/panels/4/gridPos/h` | Set panel height in dashboard grid units. |
| 186 | `/panels/4/gridPos/w` | Set panel width; 24 spans the entire dashboard. |
| 187 | `/panels/4/gridPos/x` | Set horizontal grid position; zero aligns the panel with the left edge. |
| 188 | `/panels/4/gridPos/y` | Set vertical grid position to place panels one below another. |
| 189 | `/panels/4/gridPos` | Finish this object; its named fields are complete. |
| 190 | `/panels/4/targets` | Contain LogQL queries executed by the panel. Start an ordered list of values/objects. |
| 191 | `/panels/4/targets/0` | Start an object containing named fields. |
| 192 | `/panels/4/targets/0/refId` | Name this query A so Grafana can identify its returned data. |
| 193 | `/panels/4/targets/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 194 | `/panels/4/targets/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 195 | `/panels/4/targets/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 196 | `/panels/4/targets/0/datasource` | Finish this object; its named fields are complete. |
| 197 | `/panels/4/targets/0/expr` | Define the LogQL query: select the app/environment/container, then filter or count its logs. |
| 198 | `/panels/4/targets/0/queryType` | Use a range query to show log lines or counts across the selected dashboard interval. |
| 199 | `/panels/4/targets/0/editorMode` | Display the query as editable LogQL code rather than a visual query builder. |
| 200 | `/panels/4/targets/0` | Finish this object; its named fields are complete. |
| 201 | `/panels/4/targets` | Finish this list. |
| 202 | `/panels/4/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an object containing named fields. |
| 203 | `/panels/4/options/showTime` | Display each log entry's timestamp. |
| 204 | `/panels/4/options/showLabels` | Display stream labels such as namespace, pod and container. |
| 205 | `/panels/4/options/sortOrder` | Show the newest matching log lines first. |
| 206 | `/panels/4/options/wrapLogMessage` | Wrap long messages rather than clipping them horizontally. |
| 207 | `/panels/4/options/enableLogDetails` | Allow opening a log line to inspect its labels and message. |
| 208 | `/panels/4/options` | Finish this object; its named fields are complete. |
| 209 | `/panels/4` | Finish this object; its named fields are complete. |
| 210 | `/panels` | Finish this list. |
| 211 | `/` | Finish this object; its named fields are complete. |

## infra/logging/dashboard-cloud.json

This prepared copy uses the existing Grafana Cloud datasource UID grafanacloud-logs. Preparing this file does not connect Alloy to Cloud Loki or import the dashboard into the account. Grafana Cloud work is deferred at the user's request.

| Source line | JSON field/path | Explanation |
| --- | --- | --- |
| 1 | `/` | Start an object containing named fields. |
| 2 | `/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 3 | `/title` | Set the readable dashboard/panel title. |
| 4 | `/schemaVersion` | Declare the dashboard JSON schema understood by Grafana. |
| 5 | `/version` | Track this dashboard document's revision. |
| 6 | `/refresh` | Refresh panel queries automatically every ten seconds. |
| 7 | `/time` | Set the default visible query time range. Start an object containing named fields. |
| 8 | `/time/from` | Start the default range thirty minutes before now. |
| 9 | `/time/to` | End the default range at the current time. |
| 10 | `/time` | Finish this object; its named fields are complete. |
| 11 | `/tags` | Attach search labels so this dashboard is easier to find. Start an ordered list of values/objects. |
| 12 | `/tags/0` | Attach this dashboard search tag; it does not grant access or change collection. |
| 13 | `/tags/1` | Attach this dashboard search tag; it does not grant access or change collection. |
| 14 | `/tags/2` | Attach this dashboard search tag; it does not grant access or change collection. |
| 15 | `/tags` | Finish this list. |
| 16 | `/templating` | Configure dashboard variables such as the environment selector. Start an object containing named fields. |
| 17 | `/templating/list` | Contain variable definitions or legend configuration entries for this section. Start an ordered list of values/objects. |
| 18 | `/templating/list/0` | Start an object containing named fields. |
| 19 | `/templating/list/0/name` | Set the internal variable/component name referenced by other settings. |
| 20 | `/templating/list/0/label` | Set the user-visible label for the environment selector. |
| 21 | `/templating/list/0/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 22 | `/templating/list/0/query` | Provide the custom variable options dev and prod. |
| 23 | `/templating/list/0/current` | Set the initially selected variable option. Start an object containing named fields. |
| 24 | `/templating/list/0/current/text` | Set the displayed option text, such as All. |
| 25 | `/templating/list/0/current/value` | Set the machine value corresponding to the selected option. |
| 26 | `/templating/list/0/current` | Finish this object; its named fields are complete. |
| 27 | `/templating/list/0/includeAll` | Offer an All option in the namespace/environment selector. |
| 28 | `/templating/list/0/allValue` | Expand All to the regular expression dev\|prod for the Loki namespace matcher. |
| 29 | `/templating/list/0/multi` | Choose whether multiple custom options can be selected independently. |
| 30 | `/templating/list/0/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an ordered list of values/objects. Finish this list. |
| 31 | `/templating/list/0` | Finish this object; its named fields are complete. |
| 32 | `/templating/list` | Finish this list. |
| 33 | `/templating` | Finish this object; its named fields are complete. |
| 34 | `/panels` | Contain the five log/metric visualization definitions. Start an ordered list of values/objects. |
| 35 | `/panels/0` | Start an object containing named fields. |
| 36 | `/panels/0/id` | Give this panel a unique numeric ID within the dashboard. |
| 37 | `/panels/0/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 38 | `/panels/0/title` | Set the readable dashboard/panel title. |
| 39 | `/panels/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 40 | `/panels/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 41 | `/panels/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 42 | `/panels/0/datasource` | Finish this object; its named fields are complete. |
| 43 | `/panels/0/gridPos` | Place and size the panel within Grafana's 24-column dashboard grid. Start an object containing named fields. |
| 44 | `/panels/0/gridPos/h` | Set panel height in dashboard grid units. |
| 45 | `/panels/0/gridPos/w` | Set panel width; 24 spans the entire dashboard. |
| 46 | `/panels/0/gridPos/x` | Set horizontal grid position; zero aligns the panel with the left edge. |
| 47 | `/panels/0/gridPos/y` | Set vertical grid position to place panels one below another. |
| 48 | `/panels/0/gridPos` | Finish this object; its named fields are complete. |
| 49 | `/panels/0/targets` | Contain LogQL queries executed by the panel. Start an ordered list of values/objects. |
| 50 | `/panels/0/targets/0` | Start an object containing named fields. |
| 51 | `/panels/0/targets/0/refId` | Name this query A so Grafana can identify its returned data. |
| 52 | `/panels/0/targets/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 53 | `/panels/0/targets/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 54 | `/panels/0/targets/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 55 | `/panels/0/targets/0/datasource` | Finish this object; its named fields are complete. |
| 56 | `/panels/0/targets/0/expr` | Define the LogQL query: select the app/environment/container, then filter or count its logs. |
| 57 | `/panels/0/targets/0/queryType` | Use a range query to show log lines or counts across the selected dashboard interval. |
| 58 | `/panels/0/targets/0/editorMode` | Display the query as editable LogQL code rather than a visual query builder. |
| 59 | `/panels/0/targets/0` | Finish this object; its named fields are complete. |
| 60 | `/panels/0/targets` | Finish this list. |
| 61 | `/panels/0/fieldConfig` | Configure how numeric results are displayed. Start an object containing named fields. |
| 62 | `/panels/0/fieldConfig/defaults` | Apply these display settings to all numeric fields in the panel. Start an object containing named fields. |
| 63 | `/panels/0/fieldConfig/defaults/min` | Start the upload-count chart scale at zero. |
| 64 | `/panels/0/fieldConfig/defaults` | Finish this object; its named fields are complete. |
| 65 | `/panels/0/fieldConfig/overrides` | Apply no field-specific exceptions when this list is empty. Start an ordered list of values/objects. Finish this list. |
| 66 | `/panels/0/fieldConfig` | Finish this object; its named fields are complete. |
| 67 | `/panels/0/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an object containing named fields. |
| 68 | `/panels/0/options/legend` | Configure how the time-series environment labels are displayed. Start an object containing named fields. |
| 69 | `/panels/0/options/legend/displayMode` | Show the chart legend as a list. |
| 70 | `/panels/0/options/legend/placement` | Place the chart legend below the graph. |
| 71 | `/panels/0/options/legend` | Finish this object; its named fields are complete. |
| 72 | `/panels/0/options` | Finish this object; its named fields are complete. |
| 73 | `/panels/0` | Finish this object; its named fields are complete. |
| 74 | `/panels/1` | Start an object containing named fields. |
| 75 | `/panels/1/id` | Give this panel a unique numeric ID within the dashboard. |
| 76 | `/panels/1/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 77 | `/panels/1/title` | Set the readable dashboard/panel title. |
| 78 | `/panels/1/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 79 | `/panels/1/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 80 | `/panels/1/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 81 | `/panels/1/datasource` | Finish this object; its named fields are complete. |
| 82 | `/panels/1/gridPos` | Place and size the panel within Grafana's 24-column dashboard grid. Start an object containing named fields. |
| 83 | `/panels/1/gridPos/h` | Set panel height in dashboard grid units. |
| 84 | `/panels/1/gridPos/w` | Set panel width; 24 spans the entire dashboard. |
| 85 | `/panels/1/gridPos/x` | Set horizontal grid position; zero aligns the panel with the left edge. |
| 86 | `/panels/1/gridPos/y` | Set vertical grid position to place panels one below another. |
| 87 | `/panels/1/gridPos` | Finish this object; its named fields are complete. |
| 88 | `/panels/1/targets` | Contain LogQL queries executed by the panel. Start an ordered list of values/objects. |
| 89 | `/panels/1/targets/0` | Start an object containing named fields. |
| 90 | `/panels/1/targets/0/refId` | Name this query A so Grafana can identify its returned data. |
| 91 | `/panels/1/targets/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 92 | `/panels/1/targets/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 93 | `/panels/1/targets/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 94 | `/panels/1/targets/0/datasource` | Finish this object; its named fields are complete. |
| 95 | `/panels/1/targets/0/expr` | Define the LogQL query: select the app/environment/container, then filter or count its logs. |
| 96 | `/panels/1/targets/0/queryType` | Use a range query to show log lines or counts across the selected dashboard interval. |
| 97 | `/panels/1/targets/0/editorMode` | Display the query as editable LogQL code rather than a visual query builder. |
| 98 | `/panels/1/targets/0` | Finish this object; its named fields are complete. |
| 99 | `/panels/1/targets` | Finish this list. |
| 100 | `/panels/1/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an object containing named fields. |
| 101 | `/panels/1/options/showTime` | Display each log entry's timestamp. |
| 102 | `/panels/1/options/showLabels` | Display stream labels such as namespace, pod and container. |
| 103 | `/panels/1/options/sortOrder` | Show the newest matching log lines first. |
| 104 | `/panels/1/options/wrapLogMessage` | Wrap long messages rather than clipping them horizontally. |
| 105 | `/panels/1/options/enableLogDetails` | Allow opening a log line to inspect its labels and message. |
| 106 | `/panels/1/options` | Finish this object; its named fields are complete. |
| 107 | `/panels/1` | Finish this object; its named fields are complete. |
| 108 | `/panels/2` | Start an object containing named fields. |
| 109 | `/panels/2/id` | Give this panel a unique numeric ID within the dashboard. |
| 110 | `/panels/2/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 111 | `/panels/2/title` | Set the readable dashboard/panel title. |
| 112 | `/panels/2/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 113 | `/panels/2/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 114 | `/panels/2/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 115 | `/panels/2/datasource` | Finish this object; its named fields are complete. |
| 116 | `/panels/2/gridPos` | Place and size the panel within Grafana's 24-column dashboard grid. Start an object containing named fields. |
| 117 | `/panels/2/gridPos/h` | Set panel height in dashboard grid units. |
| 118 | `/panels/2/gridPos/w` | Set panel width; 24 spans the entire dashboard. |
| 119 | `/panels/2/gridPos/x` | Set horizontal grid position; zero aligns the panel with the left edge. |
| 120 | `/panels/2/gridPos/y` | Set vertical grid position to place panels one below another. |
| 121 | `/panels/2/gridPos` | Finish this object; its named fields are complete. |
| 122 | `/panels/2/targets` | Contain LogQL queries executed by the panel. Start an ordered list of values/objects. |
| 123 | `/panels/2/targets/0` | Start an object containing named fields. |
| 124 | `/panels/2/targets/0/refId` | Name this query A so Grafana can identify its returned data. |
| 125 | `/panels/2/targets/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 126 | `/panels/2/targets/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 127 | `/panels/2/targets/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 128 | `/panels/2/targets/0/datasource` | Finish this object; its named fields are complete. |
| 129 | `/panels/2/targets/0/expr` | Define the LogQL query: select the app/environment/container, then filter or count its logs. |
| 130 | `/panels/2/targets/0/queryType` | Use a range query to show log lines or counts across the selected dashboard interval. |
| 131 | `/panels/2/targets/0/editorMode` | Display the query as editable LogQL code rather than a visual query builder. |
| 132 | `/panels/2/targets/0` | Finish this object; its named fields are complete. |
| 133 | `/panels/2/targets` | Finish this list. |
| 134 | `/panels/2/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an object containing named fields. |
| 135 | `/panels/2/options/showTime` | Display each log entry's timestamp. |
| 136 | `/panels/2/options/showLabels` | Display stream labels such as namespace, pod and container. |
| 137 | `/panels/2/options/sortOrder` | Show the newest matching log lines first. |
| 138 | `/panels/2/options/wrapLogMessage` | Wrap long messages rather than clipping them horizontally. |
| 139 | `/panels/2/options/enableLogDetails` | Allow opening a log line to inspect its labels and message. |
| 140 | `/panels/2/options` | Finish this object; its named fields are complete. |
| 141 | `/panels/2` | Finish this object; its named fields are complete. |
| 142 | `/panels/3` | Start an object containing named fields. |
| 143 | `/panels/3/id` | Give this panel a unique numeric ID within the dashboard. |
| 144 | `/panels/3/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 145 | `/panels/3/title` | Set the readable dashboard/panel title. |
| 146 | `/panels/3/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 147 | `/panels/3/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 148 | `/panels/3/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 149 | `/panels/3/datasource` | Finish this object; its named fields are complete. |
| 150 | `/panels/3/gridPos` | Place and size the panel within Grafana's 24-column dashboard grid. Start an object containing named fields. |
| 151 | `/panels/3/gridPos/h` | Set panel height in dashboard grid units. |
| 152 | `/panels/3/gridPos/w` | Set panel width; 24 spans the entire dashboard. |
| 153 | `/panels/3/gridPos/x` | Set horizontal grid position; zero aligns the panel with the left edge. |
| 154 | `/panels/3/gridPos/y` | Set vertical grid position to place panels one below another. |
| 155 | `/panels/3/gridPos` | Finish this object; its named fields are complete. |
| 156 | `/panels/3/targets` | Contain LogQL queries executed by the panel. Start an ordered list of values/objects. |
| 157 | `/panels/3/targets/0` | Start an object containing named fields. |
| 158 | `/panels/3/targets/0/refId` | Name this query A so Grafana can identify its returned data. |
| 159 | `/panels/3/targets/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 160 | `/panels/3/targets/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 161 | `/panels/3/targets/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 162 | `/panels/3/targets/0/datasource` | Finish this object; its named fields are complete. |
| 163 | `/panels/3/targets/0/expr` | Define the LogQL query: select the app/environment/container, then filter or count its logs. |
| 164 | `/panels/3/targets/0/queryType` | Use a range query to show log lines or counts across the selected dashboard interval. |
| 165 | `/panels/3/targets/0/editorMode` | Display the query as editable LogQL code rather than a visual query builder. |
| 166 | `/panels/3/targets/0` | Finish this object; its named fields are complete. |
| 167 | `/panels/3/targets` | Finish this list. |
| 168 | `/panels/3/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an object containing named fields. |
| 169 | `/panels/3/options/showTime` | Display each log entry's timestamp. |
| 170 | `/panels/3/options/showLabels` | Display stream labels such as namespace, pod and container. |
| 171 | `/panels/3/options/sortOrder` | Show the newest matching log lines first. |
| 172 | `/panels/3/options/wrapLogMessage` | Wrap long messages rather than clipping them horizontally. |
| 173 | `/panels/3/options/enableLogDetails` | Allow opening a log line to inspect its labels and message. |
| 174 | `/panels/3/options` | Finish this object; its named fields are complete. |
| 175 | `/panels/3` | Finish this object; its named fields are complete. |
| 176 | `/panels/4` | Start an object containing named fields. |
| 177 | `/panels/4/id` | Give this panel a unique numeric ID within the dashboard. |
| 178 | `/panels/4/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 179 | `/panels/4/title` | Set the readable dashboard/panel title. |
| 180 | `/panels/4/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 181 | `/panels/4/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 182 | `/panels/4/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 183 | `/panels/4/datasource` | Finish this object; its named fields are complete. |
| 184 | `/panels/4/gridPos` | Place and size the panel within Grafana's 24-column dashboard grid. Start an object containing named fields. |
| 185 | `/panels/4/gridPos/h` | Set panel height in dashboard grid units. |
| 186 | `/panels/4/gridPos/w` | Set panel width; 24 spans the entire dashboard. |
| 187 | `/panels/4/gridPos/x` | Set horizontal grid position; zero aligns the panel with the left edge. |
| 188 | `/panels/4/gridPos/y` | Set vertical grid position to place panels one below another. |
| 189 | `/panels/4/gridPos` | Finish this object; its named fields are complete. |
| 190 | `/panels/4/targets` | Contain LogQL queries executed by the panel. Start an ordered list of values/objects. |
| 191 | `/panels/4/targets/0` | Start an object containing named fields. |
| 192 | `/panels/4/targets/0/refId` | Name this query A so Grafana can identify its returned data. |
| 193 | `/panels/4/targets/0/datasource` | Choose the Loki plugin and the existing datasource UID for this panel/query. Start an object containing named fields. |
| 194 | `/panels/4/targets/0/datasource/type` | Choose the Grafana panel, datasource or variable implementation for this object. |
| 195 | `/panels/4/targets/0/datasource/uid` | Set a stable dashboard or datasource ID used by links and query references. |
| 196 | `/panels/4/targets/0/datasource` | Finish this object; its named fields are complete. |
| 197 | `/panels/4/targets/0/expr` | Define the LogQL query: select the app/environment/container, then filter or count its logs. |
| 198 | `/panels/4/targets/0/queryType` | Use a range query to show log lines or counts across the selected dashboard interval. |
| 199 | `/panels/4/targets/0/editorMode` | Display the query as editable LogQL code rather than a visual query builder. |
| 200 | `/panels/4/targets/0` | Finish this object; its named fields are complete. |
| 201 | `/panels/4/targets` | Finish this list. |
| 202 | `/panels/4/options` | Supply UI/provider options; an empty array lets Grafana derive custom options from the query. Start an object containing named fields. |
| 203 | `/panels/4/options/showTime` | Display each log entry's timestamp. |
| 204 | `/panels/4/options/showLabels` | Display stream labels such as namespace, pod and container. |
| 205 | `/panels/4/options/sortOrder` | Show the newest matching log lines first. |
| 206 | `/panels/4/options/wrapLogMessage` | Wrap long messages rather than clipping them horizontally. |
| 207 | `/panels/4/options/enableLogDetails` | Allow opening a log line to inspect its labels and message. |
| 208 | `/panels/4/options` | Finish this object; its named fields are complete. |
| 209 | `/panels/4` | Finish this object; its named fields are complete. |
| 210 | `/panels` | Finish this list. |
| 211 | `/` | Finish this object; its named fields are complete. |
