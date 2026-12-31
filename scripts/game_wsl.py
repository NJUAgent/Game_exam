"""Harbor 0.31.0 sidecar compatibility for WSL2 kernels without nft_fib_inet."""
import hashlib
from importlib.metadata import version
from pathlib import Path
import shutil
import tempfile

from harbor.environments.docker.docker import DockerEnvironment
from harbor.environments.docker.utils import ensure_docker_image_built

# A new policy needs review before we transform its local-destination exceptions.
POLICY_SHA256 = "ba019876ba29c768816187995450acb42eff94dd3ef6c330516ca8fedda1b55f"


class ImagePlan(dict):
    """Per-job, immutable image IDs. No process-wide change to Harbor capabilities."""
    checked_wsl_sidecar = None


def loopback_policy(source):
    if hashlib.sha256(source).hexdigest() != POLICY_SHA256:
        raise ValueError("unexpected Harbor 0.31.0 network-policy")
    policy = source.decode()
    for verdict in ("return", "accept"):
        # Match only the two loopback prefixes on lo. Keep the resolver rules
        # above these exceptions, including Docker's 127.0.0.11 protection.
        policy = policy.replace(
            f"    fib daddr type local {verdict}",
            f'    oifname "lo" ip daddr 127.0.0.0/8 {verdict}\n'
            f'    oifname "lo" ip6 daddr ::1 {verdict}',
        )
    # Revocation must also stop already-open TCP flows and the proxy's
    # marked outbound connections, regardless of its user-space reload.
    # Keep loopback IPC, but never let the resolver forward queries in deny mode.
    policy = policy.replace("    write_allowlist\n    wait_reload\n    setup_nftables",
                            "    write_allowlist\n    setup_nftables\n    wait_reload")
    policy = policy.replace("setup_nftables() {", """setup_nftables() {
  deny_rules=""
  if [ ! -s "$ALLOWLIST" ]; then
    deny_rules='    oifname != "lo" reject'
    deny_dns="$(nft_resolver_rules 'ct direction original meta l4proto { tcp, udp }' reject)"
    deny_rules="$deny_rules
$deny_dns"
  fi""")
    return policy.replace("    meta mark $GOST_MARK accept",
                          "$deny_rules\n    meta mark $GOST_MARK accept").encode()


def probe(docker, image, digest):
    # Test the actual prepared image against the daemon kernel in a disposable
    # namespace. No host mounts, host networking or privileged container.
    docker("run", "--rm", "--network", "none", "--cap-add", "NET_ADMIN",
           "--entrypoint", "sh", image, "-ec", """
        echo "$1  /usr/local/bin/network-policy" | sha256sum -c -
        network-policy deny-all
        nft list table inet gost_egress
        network-policy allow sim
        test "$(cat /opt/egress-sidecar/allowlist.txt)" = sim
        nft list table inet gost_egress
        network-policy deny-all
        test ! -s /opt/egress-sidecar/allowlist.txt
        nft list table inet gost_egress
    """, "probe", digest)


async def prepare_sidecar(platform, images, docker, image_id):
    cls = DockerEnvironment
    context = cls._EGRESS_CONTROL_SIDECAR_CONTEXT_PATH

    async def build(ctx):
        ref = await ensure_docker_image_built(
            docker_name=cls._EGRESS_CONTROL_SIDECAR_DOCKER_NAME, docker_build_context=ctx,
            dockerfile_path=ctx / "Dockerfile", build_args={}, platform=platform,
        )
        return image_id(ref)

    if cls._egress_control_kernel_support():
        return await build(context)

    if version("harbor") != "0.31.0":
        raise RuntimeError("unsupported Harbor version for WSL2 egress")
    # Do not treat a timeout or missing probe image as a missing kernel feature.
    docker("run", "--rm", "--network", "none", "--cap-drop", "ALL",
           cls._EGRESS_CONTROL_KERNEL_PROBE_IMAGE, "sh", "-ec", """
        uname -r | grep -qi microsoft-standard-WSL2
        zcat /proc/config.gz > /tmp/kernel
        grep -qE '^CONFIG_NF_TABLES_INET=[ym]' /tmp/kernel
        if grep -qE '^CONFIG_NFT_FIB_INET=[ym]' /tmp/kernel; then exit 1; fi
    """)
    with tempfile.TemporaryDirectory() as scratch:
        ctx = Path(scratch) / context.name
        shutil.copytree(context, ctx)
        script = ctx / "bin/network-policy"
        policy = loopback_policy(script.read_bytes())
        script.write_bytes(policy)
        image = await build(ctx)
    probe(docker, image, hashlib.sha256(policy).hexdigest())
    images.checked_wsl_sidecar = image
    return image
