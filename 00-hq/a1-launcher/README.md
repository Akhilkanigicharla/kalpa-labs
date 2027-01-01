# A1 creator

Akhil, 25 Dec 2026: create the free 12 GB Oracle server by itself whenever Hyderabad has room, and give its address to the
brain. Runs on the brain's server (repository variable N8N_ORACLE_HOST) from `kalpa-a1.timer`, one try every 10 minutes, nothing for 30
minutes after Oracle says "too many requests". It signs in as that server (instance principal, dynamic group
`kalpa-launcher`, whose policy allows only LaunchInstance, ListInstances, GetInstance, ListVnicAttachments and GetVnic), so no Oracle key or password exists anywhere.

What it creates, once: `kalpa-brain`, `VM.Standard.A1.Flex`, 2 OCPU, 12 GB, 50 GB boot volume, AD
`InEH:AP-HYDERABAD-1-AD-1`, the n8n server's subnet with a public IP, the Canonical Ubuntu 24.04 aarch64 image
Canonical-Ubuntu-24.04-aarch64-2026.09.18-0 (from Oracle's image page, 1 Jan 2027; the permission does not cover listing images), and this server's own SSH public keys. That is all of Oracle's Always Free A1
allowance since June 2026 (2 OCPU, 12 GB) and 50 of the 200 GB of free block volume.

Safety: before every try it lists the servers; any A1 that is not terminated means it never creates another, and a list
that fails means no try. Once the server runs, its IP goes to `/etc/kalpa/brain.env` as `A1_HOST` (owner-only, never the
repo), port 22 is checked, Akhil gets one Telegram line, and the timer switches itself off for good. Logs never show an IP
or an OCID. Memory cap 80 MB, nice 19, a quarter of one CPU at most.

Install, look, remove: Actions > a1-launcher (install | try | status | remove). Tests: `python3 test_launcher.py`
(pretend Oracle: full, 429, no permission, unreadable list, created, already there, terminated, signing).

## Taking the permission back (Akhil, in Oracle Cloud Shell, after the server exists)

```bash
for p in $(oci iam policy list -c "$OCI_TENANCY" --all --query "data[?contains(join(' ', statements), 'kalpa-launcher')].id" --raw-output | tr -d '[]",'); do
  oci iam policy delete --policy-id "$p" --force
done
oci iam dynamic-group delete --force --dynamic-group-id "$(oci iam dynamic-group list -c "$OCI_TENANCY" --all --query "data[?name=='kalpa-launcher'] | [0].id" --raw-output)"
```
