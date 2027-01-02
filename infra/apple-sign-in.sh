#!/usr/bin/env bash
# Tells Cognito about Sign in with Apple (ADR 0063). Run it yourself with admin credentials: Apple's private key goes from its file to Cognito and
# nowhere else. Not in the repo, not in Terraform's state, not on the command line. Run it again with a new key to replace the old one.
#
#   AWS_PROFILE=klift infra/apple-sign-in.sh <user pool id> <Services ID> <team id> <key id> <path to AuthKey_XXXX.p8>
#
# It shows nobody a button yet. That takes the repository variable APPLE_SIGN_IN=true and a deploy.
set -euo pipefail
[ $# -eq 5 ] || { grep '^#' "$0" | tail -n +2 | cut -c3-; exit 2; }
pool=$1 services_id=$2 team=$3 key_id=$4 key_file=$5
grep -q 'BEGIN PRIVATE KEY' "$key_file" || { echo "$key_file is not a private key from Apple" >&2; exit 1; }

if aws cognito-idp describe-identity-provider --user-pool-id "$pool" --provider-name SignInWithApple >/dev/null 2>&1; then
  set -- update-identity-provider
else
  set -- create-identity-provider --provider-type SignInWithApple
fi
# Only the email address is asked for: Klift has no use for a name.
# The key goes in through --provider-details: with --cli-input-json the CLI gets nothing from a pipe (#201).
jq -n --arg client "$services_id" --arg team "$team" --arg kid "$key_id" --rawfile key "$key_file" '
  {client_id: $client, team_id: $team, key_id: $kid, private_key: ($key | gsub("-----[A-Z ]+-----|\\s"; "")), authorize_scopes: "email"}' |
  aws cognito-idp "$@" --user-pool-id "$pool" --provider-name SignInWithApple --attribute-mapping email=email,email_verified=email_verified \
    --provider-details file:///dev/stdin --query 'IdentityProvider.ProviderName' --output text
