#!/bin/bash
~/p5/stop_cranes.sh >/dev/null 2>&1; sleep 1
# Usage : ./start_cranes.sh N   (1 UE par grue, UE dans le netns ue1)
N=${1:-1}; NS=ue1; CFG=~/UERANSIM/config
ip netns list | grep -qw $NS || sudo ~/netns/ue-netns.sh 1
mkdir -p ~/p5/logs
cd ~/UERANSIM
nohup ./build/nr-gnb -c $CFG/p5-gnb.yaml > ~/p5/logs/gnb.log 2>&1 &
sleep 3
sudo nohup ip netns exec $NS ./build/nr-ue -c $CFG/p5-ue.yaml -n $N > ~/p5/logs/ue.log 2>&1 &
sleep $((5 + 2*N))
~/p5/show_sessions.sh
