#!/usr/bin/env bash
# meshload: one network namespace + one CPU cgroup per simulated phone.
#   net.sh up N UP_KBIT DOWN_KBIT DELAY_MS JITTER_MS LOSS_PCT CPU_PCT
#   net.sh down N
# Every peer k (1..N) lives in netns mesh$k with address 10.77.0.(10+k) on a
# veth joined to bridge mbr0 in the root namespace. Its UPLINK (egress of the
# peer's veth) and DOWNLINK (egress of the bridge-side veth) are shaped with
# netem (delay, jitter, loss) + tbf (rate) — a weak Bangladeshi 4G link — and
# its browser runs in cgroup /sys/fs/cgroup/mesh$k capped at CPU_PCT % of one
# runner core (the "phone CPU budget"). Root only (CI runner, sudo).
set -euo pipefail
cmd=$1; n=$2

down() {
  for k in $(seq 1 "$n"); do
    ip netns del "mesh$k" 2>/dev/null || true
    ip link del "mv$k" 2>/dev/null || true
    if [ -d "/sys/fs/cgroup/mesh$k" ]; then
      for p in $(cat "/sys/fs/cgroup/mesh$k/cgroup.procs" 2>/dev/null); do kill -9 "$p" 2>/dev/null || true; done
      rmdir "/sys/fs/cgroup/mesh$k" 2>/dev/null || true
    fi
  done
  ip link del mbr0 2>/dev/null || true
}

shape() {   # shape <ns-or-empty> <dev> <kbit> <delay> <jitter> <loss>
  local ns=$1 dev=$2 kbit=$3 delay=$4 jitter=$5 loss=$6
  local run=()
  [ -n "$ns" ] && run=(ip netns exec "$ns")
  if [ "${MESH_NETEM:-1}" = "1" ]; then
    "${run[@]}" tc qdisc add dev "$dev" root handle 1: netem delay "${delay}ms" "${jitter}ms" loss "${loss}%"
    "${run[@]}" tc qdisc add dev "$dev" parent 1:1 handle 10: tbf rate "${kbit}kbit" burst 32kbit latency 200ms
  else
    "${run[@]}" tc qdisc add dev "$dev" root handle 10: tbf rate "${kbit}kbit" burst 32kbit latency 200ms
  fi
}

if [ "$cmd" = "down" ]; then down; exit 0; fi

up_kbit=$3; down_kbit=$4; delay=$5; jitter=$6; loss=$7; cpu_pct=$8
down
ip link add mbr0 type bridge
ip addr add 10.77.0.1/24 dev mbr0
ip link set mbr0 up
# bridged traffic must not meet Docker's FORWARD DROP
sysctl -qw net.bridge.bridge-nf-call-iptables=0 2>/dev/null || true
iptables -I FORWARD -i mbr0 -o mbr0 -j ACCEPT 2>/dev/null || true
grep -q '\bcpu\b' /sys/fs/cgroup/cgroup.subtree_control || echo +cpu > /sys/fs/cgroup/cgroup.subtree_control
half=$((delay / 2)); hj=$((jitter / 2 > 0 ? jitter / 2 : 1))
for k in $(seq 1 "$n"); do
  ip netns add "mesh$k"
  ip link add "mv$k" type veth peer name "mp$k"
  ip link set "mp$k" netns "mesh$k"
  ip link set "mv$k" master mbr0 up
  ip netns exec "mesh$k" ip addr add "10.77.0.$((10 + k))/24" dev "mp$k"
  ip netns exec "mesh$k" ip link set "mp$k" up
  ip netns exec "mesh$k" ip link set lo up
  # a default route: WebRTC picks its host candidate address from it
  # (without one Chrome only offers 0.0.0.0 and nothing connects)
  ip netns exec "mesh$k" ip route add default via 10.77.0.1
  # each direction carries half the round-trip delay and the loss
  shape "mesh$k" "mp$k" "$up_kbit" "$half" "$hj" "$loss"     # phone -> network
  shape "" "mv$k" "$down_kbit" "$half" "$hj" "$loss"          # network -> phone
  mkdir -p "/sys/fs/cgroup/mesh$k"
  echo "$((cpu_pct * 1000)) 100000" > "/sys/fs/cgroup/mesh$k/cpu.max"
done
# connectivity proof (phone 1 -> every other phone) before any browser
for k in $(seq 2 "$n"); do
  if ip netns exec mesh1 ping -c 1 -W 2 "10.77.0.$((10 + k))" >/dev/null 2>&1; then
    echo "ping mesh1 -> mesh$k ok"
  else
    echo "ping mesh1 -> mesh$k FAILED"; ip -br link; iptables -S FORWARD | head -5 || true
  fi
done
echo "meshload net: $n peers up=${up_kbit}k down=${down_kbit}k rtt~$((delay * 2))ms loss=${loss}%/hop cpu=${cpu_pct}%"
