#!/usr/bin/env bash
# meshload: one network namespace + one CPU cgroup per simulated phone.
#   net.sh up N UP_KBIT DOWN_KBIT DELAY_MS JITTER_MS LOSS_PCT CPU_PCT
#   net.sh down N
# Every peer k (1..N) lives in netns ${t}p$k with address 10.77.0.(10+k) on a
# veth joined to bridge "${t}br" in the root namespace. Its UPLINK (egress of the
# peer's veth) and DOWNLINK (egress of the bridge-side veth) are shaped with
# netem (delay, jitter, loss) + tbf (rate) — a weak Bangladeshi 4G link — and
# its browser runs in cgroup /sys/fs/cgroup/${t}p$k capped at CPU_PCT % of one
# runner core (the "phone CPU budget"). Root only (CI runner, sudo).
set -euo pipefail
cmd=$1; n=$2
# a fresh name space per mesh size (re-using names right after a teardown
# hit "setting the network namespace failed: Invalid argument")
t="s$n"; net="10.77.$n"

down() {
  for k in $(seq 1 "$n"); do
    ip netns del "${t}p$k" 2>/dev/null || true
    ip link del "${t}v$k" 2>/dev/null || true
    if [ -d "/sys/fs/cgroup/${t}p$k" ]; then
      for p in $(cat "/sys/fs/cgroup/${t}p$k/cgroup.procs" 2>/dev/null); do kill -9 "$p" 2>/dev/null || true; done
      rmdir "/sys/fs/cgroup/${t}p$k" 2>/dev/null || true
    fi
  done
  ip link del "${t}br" 2>/dev/null || true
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
ip link add "${t}br" type bridge
ip addr add $net.1/24 dev "${t}br"
ip link set "${t}br" up
# bridged traffic must not meet Docker's FORWARD DROP
sysctl -qw net.bridge.bridge-nf-call-iptables=0 2>/dev/null || true
iptables -I FORWARD -i "${t}br" -o "${t}br" -j ACCEPT 2>/dev/null || true
grep -q '\bcpu\b' /sys/fs/cgroup/cgroup.subtree_control || echo +cpu > /sys/fs/cgroup/cgroup.subtree_control
half=$((delay / 2)); hj=$((jitter / 2 > 0 ? jitter / 2 : 1))
for k in $(seq 1 "$n"); do
  ip netns add "${t}p$k"
  ip link add "${t}v$k" type veth peer name "${t}q$k"
  ip link set "${t}q$k" netns "${t}p$k"
  ip link set "${t}v$k" master "${t}br" up
  ip netns exec "${t}p$k" ip addr add "$net.$((10 + k))/24" dev "${t}q$k"
  ip netns exec "${t}p$k" ip link set "${t}q$k" up
  ip netns exec "${t}p$k" ip link set lo up
  # a default route: WebRTC picks its host candidate address from it
  # (without one Chrome only offers 0.0.0.0 and nothing connects)
  ip netns exec "${t}p$k" ip route add default via $net.1
  # each direction carries half the round-trip delay and the loss
  shape "${t}p$k" "${t}q$k" "$up_kbit" "$half" "$hj" "$loss"     # phone -> network
  shape "" "${t}v$k" "$down_kbit" "$half" "$hj" "$loss"          # network -> phone
  mkdir -p "/sys/fs/cgroup/${t}p$k"
  echo "$((cpu_pct * 1000)) 100000" > "/sys/fs/cgroup/${t}p$k/cpu.max"
done
# connectivity proof (phone 1 -> every other phone) before any browser
for k in $(seq 2 "$n"); do
  if ip netns exec "${t}p1" ping -c 1 -W 2 "$net.$((10 + k))" >/dev/null 2>&1; then
    echo "ping mesh1 -> ${t}p$k ok"
  else
    echo "ping mesh1 -> ${t}p$k FAILED"; ip -br link; iptables -S FORWARD | head -5 || true
  fi
done
echo "meshload net: $n peers up=${up_kbit}k down=${down_kbit}k rtt~$((delay * 2))ms loss=${loss}%/hop cpu=${cpu_pct}%"
