#!/usr/bin/env bash
# Create the Azure server for Groupchat Gazette (run once, after `az login`).
#
#   ./deploy/azure/create-server.sh [address-name]     # default: groupchat-gazette
#
# Makes a resource group, a small Ubuntu VM with a fixed address, and opens ports 22, 80 and 443.
# Sizes and disk are the ones Azure lists as free for 12 months; the public IP may use a little student credit.
# Delete everything again with: az group delete --name gazette
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
AZ="${AZ:-$REPO/.tools/azure/bin/az}"
GROUP=gazette
NAME="${1:-groupchat-gazette}"
KEY="$HOME/.ssh/gazette_azure"
STATE="$REPO/data/azure-server"
# The regions this student subscription allows (Azure policy "Allowed resource deployment regions"), nearest first.
REGIONS="${REGIONS:-indiasouthcentral indonesiacentral eastasia japaneast austriaeast}"
SIZES="${SIZES:-Standard_B2ats_v2 Standard_B1s}"

die() { echo "error: $*" >&2; exit 1; }
[[ "$NAME" =~ ^[a-z][a-z0-9-]{2,60}[a-z0-9]$ ]] || die "use lowercase letters, digits and dashes for the address name"
"$AZ" account show >/dev/null 2>&1 || die "not signed in. Run: $AZ login"
[[ ! -f "$STATE" ]] || die "a server is already recorded in $STATE"
[[ "$("$AZ" group exists --name "$GROUP")" == false ]] || die "a resource group named '$GROUP' already exists; check it in the Azure portal first"
mkdir -p "$REPO/data" "$HOME/.ssh"
[[ -f "$KEY" ]] || ssh-keygen -q -t ed25519 -N "" -C gazette-azure -f "$KEY"

# Student subscriptions allow only some regions and sizes, so try until one is accepted.
for region in $REGIONS; do
  for size in $SIZES; do
    echo "Trying $size in ${region}..."
    "$AZ" group create --name "$GROUP" --location "$region" --output none 2>/dev/null \
      || { echo "  region not available"; break; }
    if "$AZ" vm create --resource-group "$GROUP" --name gazette --location "$region" --size "$size" \
      --image Ubuntu2404 --admin-username azureuser --ssh-key-values "$KEY.pub" \
      --public-ip-address-dns-name "$NAME" --public-ip-sku Standard \
      --os-disk-size-gb 64 --storage-sku Premium_LRS --output none 2>"$STATE.err"; then
      "$AZ" vm open-port --resource-group "$GROUP" --name gazette --port 80,443 --priority 900 --output none
      host="$NAME.$region.cloudapp.azure.com"
      echo "$host" >"$STATE"
      rm -f "$STATE.err"
      echo "Server ready: $host ($size)"
      exit 0
    fi
    grep -oE '\(?(SkuNotAvailable|RequestDisallowedByAzure|QuotaExceeded|DnsRecordInUse|[A-Z][A-Za-z]+)\)' "$STATE.err" | sort -u | head -3 || true
    if grep -q DnsRecordInUse "$STATE.err"; then die "the name '$NAME' is taken in $region; pass another name"; fi
    # Remove half-created leftovers before the next attempt. The group holds nothing but this server.
    "$AZ" group delete --name "$GROUP" --yes --output none 2>/dev/null || true
  done
done
die "no region accepted the server (last message in $STATE.err)"
